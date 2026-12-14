from odoo import _, api, models
from odoo.exceptions import AccessError, UserError


class ReportCertificat(models.AbstractModel):
    _name = 'report.effacement_certifie.certificat'
    _description = "Certificat d'effacement"

    @api.model
    def _get_report_values(self, docids, data=None):
        if not self.env.user.has_group('effacement_certifie.group_responsable'):
            raise AccessError(_("Seul un responsable peut imprimer le certificat."))
        demandes = self.env['effacement.demande'].browse(docids)
        if any(demande.state != 'certifie' for demande in demandes):
            raise UserError(_("Le certificat s'imprime uniquement pour une demande certifiée."))
        return {'doc_ids': docids, 'doc_model': 'effacement.demande', 'docs': demandes}
