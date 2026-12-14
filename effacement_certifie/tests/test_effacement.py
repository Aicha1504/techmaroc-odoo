from psycopg2 import IntegrityError

from odoo import Command, fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestEffacement(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.technicien = new_test_user(cls.env, 'tech_test', 'effacement_certifie.group_technicien')
        cls.responsable = new_test_user(cls.env, 'resp_test', 'effacement_certifie.group_responsable')
        cls.autre = new_test_user(cls.env, 'autre_test', 'base.group_user')
        cls.client_test = cls.env['res.partner'].create({'name': "Client test"})

    def _demande(self, *disques):
        return self.env['effacement.demande'].with_user(self.technicien).create({
            'client_id': self.client_test.id,
            'support_ids': [Command.create({'equipement': "PC", **d}) for d in disques],
        })

    def _demande_a_verifier(self):
        demande = self._demande(
            {'name': 'A1', 'resultat': 'efface'},
            {'name': 'A2', 'resultat': 'detruit', 'methode': 'destruction'})
        demande.action_demarrer()
        demande.action_envoyer_verification()
        return demande

    def test_calculs(self):
        demande = self._demande({'name': 'A1', 'resultat': 'efface'}, {'name': 'A2', 'methode': 'destruction'})
        self.assertRegex(demande.name, r'^EFF/\d{4}/\d{4}$')
        self.assertEqual((demande.nb_supports, demande.progression, demande.montant_total), (2, 50, 250))
        self.assertEqual(demande.support_ids[0].date_traitement, fields.Date.context_today(demande))
        self.assertFalse(demande.support_ids[1].date_traitement)

    def test_parcours_complet(self):
        demande = self._demande_a_verifier()
        demande.with_user(self.responsable).action_certifier()
        self.assertEqual(demande.state, 'certifie')
        self.assertEqual(demande.responsable_id, self.responsable)
        commande = demande.sudo().sale_order_id
        self.assertEqual((commande.state, commande.amount_untaxed, len(commande.order_line)), ('sale', 250, 2))
        self.assertEqual(commande.partner_id, self.client_test)
        with self.assertRaises(UserError):
            demande.with_user(self.responsable).action_certifier()

    def test_renvoi(self):
        demande = self._demande_a_verifier()
        demande.with_user(self.responsable).action_renvoyer()
        self.assertEqual(demande.state, 'en_cours')

    def test_disque_non_traite_bloque(self):
        demande = self._demande({'name': 'A1'}, {'name': 'A2', 'resultat': 'echec'})
        demande.action_demarrer()
        with self.assertRaisesRegex(UserError, 'A1, A2'):
            demande.action_envoyer_verification()

    def test_demande_sans_disque(self):
        with self.assertRaises(UserError):
            self._demande().action_demarrer()

    def test_technicien_ne_certifie_pas(self):
        demande = self._demande_a_verifier()
        with self.assertRaises(AccessError):
            demande.action_certifier()
        with self.assertRaises(AccessError):
            demande.action_renvoyer()
        # Même en contournant les boutons
        with self.assertRaises(AccessError):
            demande.write({'state': 'certifie'})

    def test_creation_toujours_recue(self):
        Demande = self.env['effacement.demande'].with_user(self.technicien)
        # Cas du "+" dans la colonne "Certifié" du kanban
        demande = Demande.with_context(default_state='certifie').create({'client_id': self.client_test.id})
        self.assertEqual(demande.state, 'recu')
        with self.assertRaises(AccessError):
            Demande.create({'client_id': self.client_test.id, 'state': 'certifie'})

    def test_verrouillage(self):
        demande = self._demande_a_verifier()
        with self.assertRaises(UserError):
            demande.support_ids[0].write({'capacite': 10})
        demande = demande.with_user(self.responsable)
        demande.action_certifier()
        for action in (
            lambda: demande.write({'note': "modifié"}),
            lambda: demande.support_ids[0].write({'capacite': 10}),
            lambda: demande.support_ids[0].unlink(),
            lambda: self.env['effacement.support'].create(
                {'demande_id': demande.id, 'name': 'A3', 'equipement': "PC"}),
            demande.unlink,
        ):
            with self.assertRaises(UserError):
                action()

    @mute_logger('odoo.sql_db')
    def test_contraintes(self):
        for disques in (
            ({'name': 'A1'}, {'name': 'A1'}),
            ({'name': 'A1', 'capacite': 0},),
            ({'name': 'A1', 'prix': -1},),
        ):
            with self.assertRaises(IntegrityError), self.env.cr.savepoint():
                self._demande(*disques)
        with self.assertRaises(ValidationError):
            self._demande({'name': 'A1', 'resultat': 'detruit', 'methode': 'logiciel'})
        with self.assertRaises(ValidationError):
            self._demande({'name': 'A1'}).write({'date_prevue': '2000-01-01'})

    def test_droits(self):
        demande = self._demande({'name': 'A1'})
        with self.assertRaises(AccessError):
            demande.unlink()
        with self.assertRaises(AccessError):
            demande.with_user(self.autre).read(['name'])
        demande.with_user(self.responsable).unlink()

    def test_certificat(self):
        demande = self._demande_a_verifier()
        rapport = self.env['ir.actions.report'].with_user(self.responsable)
        with self.assertRaises(UserError):
            rapport._render_qweb_html('effacement_certifie.certificat', demande.ids)
        demande.with_user(self.responsable).action_certifier()
        html = rapport._render_qweb_html('effacement_certifie.certificat', demande.ids)[0].decode()
        self.assertIn(demande.name, html)
        self.assertIn('A2', html)
        with self.assertRaises(AccessError):
            rapport.with_user(self.technicien)._render_qweb_html('effacement_certifie.certificat', demande.ids)
