import base64

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import image as image_tools


class CarteleraEvidenceWizard(models.TransientModel):
    _name = 'l10n.ve.cartelera.evidence.wizard'
    _description = 'Wizard para subir evidencia de cartelera'

    cartelera_status_id = fields.Many2one(
        'l10n.ve.cartelera.status',
        string='Snapshot Cartelera',
        required=True,
        default=lambda self: self.env.context.get('default_cartelera_status_id'),
    )
    image = fields.Binary(
        string='Imagen',
        required=True,
        attachment=True,
    )
    filename = fields.Char(string='Nombre del archivo')
    file_size_mb = fields.Float(
        string='Tamaño (MB)',
        compute='_compute_file_size_mb',
        store=False,
    )
    notes = fields.Text(string='Notas')

    @api.depends('image')
    def _compute_file_size_mb(self):
        for rec in self:
            if rec.image:
                rec.file_size_mb = len(base64.b64decode(rec.image)) / (1024 * 1024)
            else:
                rec.file_size_mb = 0.0

    def _get_max_size_mb(self):
        """Obtiene el tamaño máximo permitido en MB desde ir.config_parameter (usa modelo)."""
        return self.env['l10n.ve.cartelera.evidence']._get_max_size_mb()

    def _detect_extension_from_bytes(self, image_data):
        """Detecta extensión (png/jpg/webp/pdf) por magic bytes si falta filename."""
        if not image_data:
            return ''
        try:
            raw = base64.b64decode(image_data)[:16]
        except Exception:
            return ''
        if raw.startswith(b'\x89PNG\r\n\x1a\n'):
            return 'png'
        if raw.startswith(b'\xff\xd8\xff'):
            return 'jpg'
        if len(raw) >= 12 and raw[:4] == b'RIFF' and raw[8:12] == b'WEBP':
            return 'webp'
        if raw.startswith(b'%PDF-'):
            return 'pdf'
        return ''

    def _get_extension(self):
        """Extrae la extensión del filename (sin punto, lowercase) o por magic bytes."""
        if self.filename and '.' in self.filename:
            return self.filename.rsplit('.', 1)[-1].lower()
        return self._detect_extension_from_bytes(self.image)

    def _compress_image(self, image_data):
        """Comprime una imagen a 1024x1024 manteniendo aspect ratio.

        Args:
            image_data: base64-encoded image data
        Returns:
            base64-encoded compressed image data
        """
        if not image_data:
            return image_data
        # Decode base64 to bytes for image_process
        image_bytes = base64.b64decode(image_data)
        # image_process returns bytes; Odoo Binary field handles base64 encoding
        compressed_bytes = image_tools.image_process(image_bytes, size=(1024, 1024))
        # Return base64 string for Binary field assignment
        return base64.b64encode(compressed_bytes).decode()

    def _get_size_mb(self, image_data):
        """Calcula el tamaño en MB de un binario base64."""
        if not image_data:
            return 0.0
        return len(base64.b64decode(image_data)) / (1024 * 1024)

    def action_upload(self):
        """Crea la evidencia y cierra el wizard con validación y compresión."""
        self.ensure_one()

        ext = self._get_extension()
        image_data = self.image
        max_mb = self._get_max_size_mb()

        # 1. Si es imagen soportada, comprimir
        if ext in ('jpg', 'jpeg', 'png', 'webp'):
            image_data = self._compress_image(self.image)
        # 2. Si es PDF, no comprimir
        elif ext == 'pdf':
            pass  # usar image tal cual
        # 3. Si extensión no reconocible o sin filename, no comprimir
        else:
            pass  # usar image tal cual

        # 4. Validar tamaño del archivo final (post-compresión si aplica)
        size_mb = self._get_size_mb(image_data)
        if size_mb > max_mb:
            raise UserError(
                f"El archivo '{self.filename or 'sin nombre'}' pesa "
                f"{size_mb:.1f} MB y supera el límite de "
                f"{max_mb:.1f} MB. Reduce su tamaño antes de subir."
            )

        # 5. Rechazar formatos no soportados (solo después de validar tamaño)
        if ext not in ('jpg', 'jpeg', 'png', 'webp', 'pdf'):
            raise UserError(
                "Formato no soportado. Sube una imagen "
                "(JPG/PNG/WEBP) o un PDF."
            )

        # 6. Crear la evidence
        self.env['l10n.ve.cartelera.evidence'].create({
            'cartelera_status_id': self.cartelera_status_id.id,
            'filename': self.filename or f'evidencia.{ext}',
            'image': image_data,
            'notes': self.notes,
        })
        return {'type': 'ir.actions.act_window_close'}
