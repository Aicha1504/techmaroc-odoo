from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import clean_context

# Champs remplis uniquement par le module (boutons), jamais à la main
CHAMPS_SYSTEME = {'name', 'state', 'responsable_id', 'date_certification', 'sale_order_id'}
# Champs figés une fois la demande certifiée (règle R8)
CHAMPS_VERROUILLES = CHAMPS_SYSTEME | {
    'client_id', 'date_reception', 'date_prevue', 'technicien_id', 'support_ids', 'company_id', 'note'}


class EffacementDemande(models.Model):
    _name = 'effacement.demande'
    _description = "Demande d'effacement"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_reception desc, id desc'

    name = fields.Char("Référence", default="Nouveau", readonly=True, copy=False)
    client_id = fields.Many2one('res.partner', string="Client", required=True, tracking=True)
    date_reception = fields.Date("Date de réception", required=True, default=fields.Date.context_today)
    date_prevue = fields.Date(
        "Date prévue", required=True,
        default=lambda self: fields.Date.context_today(self) + timedelta(days=7))
    technicien_id = fields.Many2one(
        'res.users', string="Technicien", required=True, tracking=True,
        default=lambda self: self.env.user,
        domain=lambda self: [('groups_id', 'in', self.env.ref('effacement_certifie.group_technicien').ids)])
    support_ids = fields.One2many('effacement.support', 'demande_id', string="Disques")
    note = fields.Text("Remarques")
    company_id = fields.Many2one(
        'res.company', string="Société", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')

    # Champs calculés (règles R2 et R3)
    nb_supports = fields.Integer("Nombre de disques", compute='_compute_totaux', store=True)
    progression = fields.Float("Progression (%)", compute='_compute_totaux', store=True, aggregator='avg')
    montant_total = fields.Monetary("Montant total", compute='_compute_totaux', store=True)

    state = fields.Selection([
        ('recu', "Reçu"),
        ('en_cours', "En cours"),
        ('a_verifier', "À vérifier"),
        ('certifie', "Certifié"),
    ], string="État", default='recu', readonly=True, copy=False, tracking=True, group_expand=True)
    responsable_id = fields.Many2one('res.users', string="Certifié par", readonly=True, copy=False)
    date_certification = fields.Date("Date de certification", readonly=True, copy=False)
    sale_order_id = fields.Many2one('sale.order', string="Commande de vente", readonly=True, copy=False)

    @api.depends('support_ids.resultat', 'support_ids.prix')
    def _compute_totaux(self):
        for demande in self:
            supports = demande.support_ids
            traites = supports.filtered('est_traite')
            demande.nb_supports = len(supports)
            demande.progression = 100 * len(traites) / len(supports) if supports else 0
            demande.montant_total = sum(supports.mapped('prix'))

    @api.constrains('date_reception', 'date_prevue')
    def _check_dates(self):
        for demande in self:
            if demande.date_prevue < demande.date_reception:
                raise ValidationError(_("La date prévue ne peut pas précéder la date de réception."))

    # ------------------------------------------------------------------
    # Création, modification, suppression
    # ------------------------------------------------------------------
    def _verifier_champs_systeme(self, vals):
        if not self.env.su and CHAMPS_SYSTEME & set(vals):
            raise AccessError(_("Ces informations se modifient uniquement avec les boutons de la demande."))

    @api.model
    def default_get(self, fields_list):
        # Le "+" d'une colonne kanban propose l'état de la colonne : une demande commence toujours à "Reçu"
        interdits = {'default_' + champ for champ in CHAMPS_SYSTEME}
        contexte = {cle: val for cle, val in self.env.context.items() if cle not in interdits}
        return super(EffacementDemande, self.with_context(contexte)).default_get(fields_list)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._verifier_champs_systeme(vals)
            vals['name'] = self.env['ir.sequence'].next_by_code('effacement.demande')
        return super().create(vals_list)

    def write(self, vals):
        self._verifier_champs_systeme(vals)
        if CHAMPS_VERROUILLES & set(vals) and 'certifie' in self.mapped('state'):
            raise UserError(_("Une demande certifiée n'est plus modifiable."))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_sauf_certifie(self):
        if 'certifie' in self.mapped('state'):
            raise UserError(_("Une demande certifiée ne peut pas être supprimée."))

    # ------------------------------------------------------------------
    # Boutons du workflow
    # ------------------------------------------------------------------
    def _verifier_etat(self, etat):
        if any(demande.state != etat for demande in self):
            raise UserError(_("Cette action n'est pas possible dans l'état actuel de la demande."))

    def _verifier_responsable(self):
        if not self.env.user.has_group('effacement_certifie.group_responsable'):
            raise AccessError(_("Seul un responsable peut faire cette action."))

    def _verifier_disques_traites(self):
        for demande in self:
            if not demande.support_ids:
                raise UserError(_("Ajoutez au moins un disque à la demande."))
            restants = demande.support_ids.filtered(lambda s: not s.est_traite)
            if restants:
                raise UserError(_(
                    "Ces disques ne sont ni effacés ni détruits : %s", ", ".join(restants.mapped('name'))))

    def action_demarrer(self):
        self.check_access('write')
        self._verifier_etat('recu')
        if any(not demande.support_ids for demande in self):
            raise UserError(_("Ajoutez au moins un disque à la demande."))
        self.sudo().write({'state': 'en_cours'})

    def action_envoyer_verification(self):
        self.check_access('write')
        self._verifier_etat('en_cours')
        self._verifier_disques_traites()
        self.sudo().write({'state': 'a_verifier'})

    def action_renvoyer(self):
        self.check_access('write')
        self._verifier_responsable()
        self._verifier_etat('a_verifier')
        self.sudo().write({'state': 'en_cours'})

    def action_certifier(self):
        self.check_access('write')
        self._verifier_responsable()
        self._verifier_etat('a_verifier')
        self._verifier_disques_traites()
        for demande in self:
            commande = demande._creer_commande()
            demande.sudo().write({
                'state': 'certifie',
                'responsable_id': self.env.uid,
                'date_certification': fields.Date.context_today(self),
                'sale_order_id': commande.id,
            })

    def _creer_commande(self):
        """Crée et confirme la commande de vente, une ligne par disque (règle R9)."""
        self.ensure_one()
        # sudo : le responsable n'a pas forcément de droits dans l'application Ventes
        commande = self.env['sale.order'].with_context(clean_context(self.env.context)).sudo().with_company(self.company_id).create({
            'partner_id': self.client_id.id,
            'company_id': self.company_id.id,
            'origin': self.name,
            'order_line': [(0, 0, {
                'product_id': support.service_id.id,
                'name': "%s - %s (%s)" % (support.service_id.name, support.name, support.equipement),
                'product_uom_qty': 1,
                'price_unit': support.prix,
            }) for support in self.support_ids],
        })
        commande.action_confirm()
        return commande

    def action_voir_commande(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': self.sale_order_id.id,
            'view_mode': 'form',
        }

    def action_imprimer_certificat(self):
        # config=False : imprime directement, sans l'assistant de mise en page d'Odoo
        return self.env.ref('effacement_certifie.action_report_certificat').report_action(self, config=False)
