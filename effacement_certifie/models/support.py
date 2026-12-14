from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class EffacementSupport(models.Model):
    _name = 'effacement.support'
    _description = "Disque à effacer"
    _order = 'demande_id desc, id'

    name = fields.Char("N° de série", required=True)
    demande_id = fields.Many2one('effacement.demande', string="Demande", required=True, ondelete='cascade', index=True)
    client_id = fields.Many2one(related='demande_id.client_id', store=True)
    company_id = fields.Many2one(related='demande_id.company_id', store=True)
    currency_id = fields.Many2one(related='demande_id.currency_id')
    equipement = fields.Char("Équipement", required=True, help="Exemple : PC portable Dell Latitude")
    type_support = fields.Selection([
        ('hdd', "HDD"), ('ssd', "SSD"), ('usb', "USB"),
    ], string="Type", required=True, default='hdd')
    capacite = fields.Integer("Capacité (Go)", required=True, default=500)
    methode = fields.Selection([
        ('logiciel', "Effacement logiciel"), ('destruction', "Destruction physique"),
    ], string="Méthode", required=True, default='logiciel')
    resultat = fields.Selection([
        ('a_traiter', "À traiter"), ('efface', "Effacé"), ('echec', "Échec"), ('detruit', "Détruit"),
    ], string="Résultat", required=True, default='a_traiter')
    est_traite = fields.Boolean("Traité", compute='_compute_est_traite', store=True)
    date_traitement = fields.Date(
        "Date de traitement", compute='_compute_date_traitement', store=True, readonly=False)
    service_id = fields.Many2one(
        'product.product', string="Service facturé", required=True, domain=[('type', '=', 'service')],
        compute='_compute_service', store=True, readonly=False, precompute=True)
    prix = fields.Monetary("Prix", compute='_compute_prix', store=True, readonly=False, precompute=True)

    _sql_constraints = [
        ('serie_unique', 'UNIQUE(demande_id, name)', "Ce numéro de série existe déjà dans la demande."),
        ('capacite_positive', 'CHECK(capacite > 0)', "La capacité doit être supérieure à 0."),
        ('prix_positif', 'CHECK(prix >= 0)', "Le prix ne peut pas être négatif."),
    ]

    @api.depends('resultat')
    def _compute_est_traite(self):
        for support in self:
            support.est_traite = support.resultat in ('efface', 'detruit')

    @api.depends('resultat')
    def _compute_date_traitement(self):
        for support in self:
            if support.resultat == 'a_traiter':
                support.date_traitement = False
            else:
                support.date_traitement = support.date_traitement or fields.Date.context_today(support)

    @api.depends('methode')
    def _compute_service(self):
        effacement = self.env.ref('effacement_certifie.service_effacement', raise_if_not_found=False)
        destruction = self.env.ref('effacement_certifie.service_destruction', raise_if_not_found=False)
        for support in self:
            support.service_id = destruction if support.methode == 'destruction' else effacement

    @api.depends('service_id')
    def _compute_prix(self):
        for support in self:
            support.prix = support.service_id.list_price

    @api.onchange('resultat')
    def _onchange_resultat(self):
        # Un disque détruit l'est toujours par destruction physique, un disque effacé par logiciel
        if self.resultat == 'detruit':
            self.methode = 'destruction'
        elif self.resultat == 'efface':
            self.methode = 'logiciel'

    @api.constrains('resultat', 'methode')
    def _check_methode(self):
        for support in self:
            if (support.resultat, support.methode) in (('detruit', 'logiciel'), ('efface', 'destruction')):
                raise ValidationError(_("Disque %s : la méthode ne correspond pas au résultat.", support.name))

    # Les disques ne changent plus dès que la demande est envoyée en vérification
    def _verifier_verrou(self):
        if any(support.demande_id.state in ('a_verifier', 'certifie') for support in self):
            raise UserError(_("Les disques ne sont plus modifiables dans l'état actuel de la demande."))

    @api.model_create_multi
    def create(self, vals_list):
        supports = super().create(vals_list)
        supports._verifier_verrou()
        return supports

    def write(self, vals):
        self._verifier_verrou()
        res = super().write(vals)
        if 'demande_id' in vals:
            self._verifier_verrou()
        return res

    @api.ondelete(at_uninstall=False)
    def _unlink_si_modifiable(self):
        self._verifier_verrou()
