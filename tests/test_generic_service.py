"""
Tests unitaires pour GenericService.py
Couvre : fonctions pures, logique CRUD, gestion des utilisateurs,
         validation des paramètres et protection contre les injections SQL.

Exécution :
    python -m pytest tests/test_generic_service.py -v
    ou
    python -m unittest discover tests
"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock, call
import string

# ── Variables d'environnement AVANT tout import de l'application ──────────────
os.environ.setdefault('DB_USERNAME', 'test_user')
os.environ.setdefault('DB_PASSWORD', 'test_pass')
os.environ.setdefault('DB_HOST', 'localhost')
os.environ.setdefault('DB_PORT', '3306')
os.environ.setdefault('DATABASE_NAME', 'test_db')
os.environ.setdefault('ROUTE_PREFIX', '/api')
os.environ.setdefault('SECRET_KEY', 'test_secret_key_for_unit_tests')

from flask import Flask


# ── Fabrique d'application Flask minimale pour les tests ─────────────────────

def _create_test_app():
    app = Flask(__name__)
    app.config.update({
        'TESTING': True,
        'SECRET_KEY': 'test_secret',
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SQLALCHEMY_TRACK_MODIFICATIONS': False,
    })
    return app


# ─────────────────────────────────────────────────────────────────────────────
# 1. FONCTIONS PURES (aucune dépendance externe)
# ─────────────────────────────────────────────────────────────────────────────

class TestGenererMotAleatoir(unittest.TestCase):
    """Tests de generer_mot_aleatoir() — génération de mot de passe aléatoire."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def _fn(self):
        from app.main.services.GenericService import generer_mot_aleatoir
        return generer_mot_aleatoir

    def test_longueur_exactement_8(self):
        mot = self._fn()()
        self.assertEqual(len(mot), 8, "Le mot de passe doit faire exactement 8 caractères.")

    def test_caracteres_dans_jeu_autorise(self):
        jeu = set(string.ascii_letters + string.digits + "!@#$%^&*_-")
        mot = self._fn()()
        for c in mot:
            self.assertIn(c, jeu, f"Caractère '{c}' non autorisé dans le mot de passe.")

    def test_retourne_une_chaine(self):
        self.assertIsInstance(self._fn()(), str)

    def test_unicite_statistique(self):
        """100 appels doivent produire au moins 90 mots distincts."""
        fn = self._fn()
        mots = {fn() for _ in range(100)}
        self.assertGreater(len(mots), 90, "La génération ne semble pas aléatoire.")


# ─────────────────────────────────────────────────────────────────────────────

class TestStrToSnakeCase(unittest.TestCase):
    """Tests de str_to_snake_case() — conversion CamelCase → snake_case."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def _fn(self):
        from app.main.services.GenericService import str_to_snake_case
        return str_to_snake_case

    def test_camel_case_simple(self):
        self.assertEqual(self._fn()('GenericService'), 'generic_service')

    def test_camel_case_deux_mots(self):
        self.assertEqual(self._fn()('CourrierArrivee'), 'courrier_arrivee')

    def test_deja_en_snake_case(self):
        self.assertEqual(self._fn()('generic_service'), 'generic_service')

    def test_un_seul_mot_minuscule(self):
        self.assertEqual(self._fn()('budget'), 'budget')

    def test_plusieurs_majuscules_consecutives(self):
        self.assertEqual(self._fn()('PlanStrategique'), 'plan_strategique')


# ─────────────────────────────────────────────────────────────────────────────

class TestNomDeLaTable(unittest.TestCase):
    """Tests de NomDeLaTable() — conversion 'module.Classe' → 'module_classe'."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def _fn(self):
        from app.main.services.GenericService import NomDeLaTable
        return NomDeLaTable

    def test_module_generic(self):
        self.assertEqual(self._fn()('generic.Utilisateur'), 'generic_utilisateur')

    def test_module_geb(self):
        self.assertEqual(self._fn()('geb.Budget'), 'geb_budget')

    def test_module_ged(self):
        self.assertEqual(self._fn()('ged.Document'), 'ged_document')

    def test_module_gec(self):
        self.assertEqual(self._fn()('gec.Armoire'), 'gec_armoire')

    def test_module_gef(self):
        self.assertEqual(self._fn()('gef.Compte'), 'gef_compte')

    def test_classe_en_minuscule_dans_resultat(self):
        resultat = self._fn()('generic.Groupe')
        self.assertTrue(resultat.islower(), "Le résultat doit être entièrement en minuscules.")


# ─────────────────────────────────────────────────────────────────────────────
# 2. set_instance_attribut — logique de mapping params → attributs
# ─────────────────────────────────────────────────────────────────────────────

class TestSetInstanceAttribut(unittest.TestCase):
    """Tests de set_instance_attribut() — affectation des attributs d'une instance."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def _fn(self):
        from app.main.services.GenericService import set_instance_attribut
        return set_instance_attribut

    @staticmethod
    def _make_obj():
        class Obj:
            pass
        return Obj()

    def test_true_converti_en_1(self):
        obj = self._make_obj()
        self._fn()({'actif': 'true'}, obj, new=False)
        self.assertEqual(obj.actif, 1)

    def test_false_converti_en_0(self):
        obj = self._make_obj()
        self._fn()({'actif': 'false'}, obj, new=False)
        self.assertEqual(obj.actif, 0)

    def test_chaine_vide_converti_en_none(self):
        obj = self._make_obj()
        self._fn()({'description': ''}, obj, new=False)
        self.assertIsNone(obj.description)

    def test_valeur_texte_normale_inchangee(self):
        obj = self._make_obj()
        self._fn()({'nom': 'Alice'}, obj, new=False)
        self.assertEqual(obj.nom, 'Alice')

    def test_valeur_numerique_inchangee(self):
        obj = self._make_obj()
        self._fn()({'ordre': '5'}, obj, new=False)
        self.assertEqual(obj.ordre, '5')

    def test_id_inclus_lors_dune_modification(self):
        obj = self._make_obj()
        self._fn()({'id': '99', 'nom': 'Test'}, obj, new=False)
        self.assertEqual(obj.id, '99')

    def test_id_exclu_lors_dune_nouvelle_insertion(self):
        obj = self._make_obj()
        self._fn()({'id': '99', 'nom': 'Test'}, obj, new=True)
        self.assertFalse(hasattr(obj, 'id'), "L'id ne doit pas être affecté pour une nouvelle instance.")

    def test_positionDansCasier_toujours_ignore(self):
        obj = self._make_obj()
        self._fn()({'positionDansCasier': '3', 'nom': 'test'}, obj, new=False)
        self.assertFalse(hasattr(obj, 'positionDansCasier'))
        self.assertEqual(obj.nom, 'test')

    def test_plusieurs_attributs_simultanes(self):
        obj = self._make_obj()
        self._fn()({'nom': 'Bob', 'actif': 'true', 'description': ''}, obj, new=False)
        self.assertEqual(obj.nom, 'Bob')
        self.assertEqual(obj.actif, 1)
        self.assertIsNone(obj.description)


# ─────────────────────────────────────────────────────────────────────────────
# 3. get_all — validation des paramètres et construction de requête
# ─────────────────────────────────────────────────────────────────────────────

class TestGetAll(unittest.TestCase):
    """Tests de get_all() — listage générique avec filtres et pagination."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    @patch('app.main.services.GenericService.db')
    def test_vue_invalide_retourne_400(self, mock_db):
        from app.main.services.GenericService import get_all
        response = get_all({'vue': 'DROP TABLE users;--'})
        self.assertEqual(response[1], 400)

    @patch('app.main.services.GenericService.db')
    def test_classe_vide_retourne_400(self, mock_db):
        from app.main.services.GenericService import get_all
        response = get_all({'classe': ''})
        self.assertEqual(response[1], 400)

    @patch('app.main.services.GenericService.db')
    def test_vue_valide_retourne_data_et_total(self, mock_db):
        from app.main.services.GenericService import get_all
        import json

        mock_db.session.expire_all = MagicMock()
        mock_db.session.remove = MagicMock()

        fake_row = {'id': 1, 'nom': 'Alice'}
        exec_data = MagicMock()
        exec_data.__iter__ = MagicMock(return_value=iter([fake_row]))
        exec_total = MagicMock()
        exec_total.first.return_value = [1]
        mock_db.session.execute.side_effect = [exec_data, exec_total]

        response = get_all({'vue': 'generic_utilisateur'})
        data = json.loads(response.data)

        self.assertIn('data', data)
        self.assertIn('total', data)

    @patch('app.main.services.GenericService.db')
    def test_erreur_db_retourne_500(self, mock_db):
        from app.main.services.GenericService import get_all
        mock_db.session.expire_all = MagicMock()
        mock_db.session.remove = MagicMock()
        mock_db.session.execute.side_effect = Exception("Connexion refusée")

        response = get_all({'vue': 'generic_utilisateur'})
        self.assertEqual(response[1], 500)

    @patch('app.main.services.GenericService.db')
    def test_pagination_avec_limit_et_start(self, mock_db):
        from app.main.services.GenericService import get_all
        import json

        mock_db.session.expire_all = MagicMock()
        mock_db.session.remove = MagicMock()

        exec_data = MagicMock()
        exec_data.__iter__ = MagicMock(return_value=iter([]))
        exec_total = MagicMock()
        exec_total.first.return_value = [0]
        mock_db.session.execute.side_effect = [exec_data, exec_total]

        params = {'vue': 'generic_utilisateur', 'limit': '10', 'start': '0'}
        response = get_all(params)
        data = json.loads(response.data)
        self.assertIn('data', data)


# ─────────────────────────────────────────────────────────────────────────────
# 4. listerOr — recherche globale avec conditions OR/AND
# ─────────────────────────────────────────────────────────────────────────────

class TestListerOr(unittest.TestCase):
    """Tests de listerOr() — recherche multi-colonnes avec conditions OR."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    @patch('app.main.services.GenericService.db')
    def test_vue_invalide_retourne_400(self, mock_db):
        from app.main.services.GenericService import listerOr
        response = listerOr({'vue': '1nvalid!'})
        self.assertEqual(response[1], 400)

    @patch('app.main.services.GenericService.db')
    def test_classe_vide_retourne_400(self, mock_db):
        from app.main.services.GenericService import listerOr
        response = listerOr({'classe': ''})
        self.assertEqual(response[1], 400)

    @patch('app.main.services.GenericService.db')
    def test_vue_valide_retourne_data(self, mock_db):
        from app.main.services.GenericService import listerOr
        import json

        mock_db.session.expire_all = MagicMock()
        mock_db.session.remove = MagicMock()

        exec_data = MagicMock()
        exec_data.__iter__ = MagicMock(return_value=iter([{'id': 1, 'nom': 'Test'}]))
        exec_total = MagicMock()
        exec_total.first.return_value = [1]
        mock_db.session.execute.side_effect = [exec_data, exec_total]

        response = listerOr({'vue': 'generic_utilisateur'})
        data = json.loads(response.data)
        self.assertIn('data', data)

    @patch('app.main.services.GenericService.db')
    def test_erreur_db_retourne_500(self, mock_db):
        from app.main.services.GenericService import listerOr
        mock_db.session.expire_all = MagicMock()
        mock_db.session.remove = MagicMock()
        mock_db.session.execute.side_effect = Exception("Timeout")

        response = listerOr({'vue': 'generic_utilisateur'})
        self.assertEqual(response[1], 500)


# ─────────────────────────────────────────────────────────────────────────────
# 5. get_total_count — comptage d'enregistrements
# ─────────────────────────────────────────────────────────────────────────────

class TestGetTotalCount(unittest.TestCase):
    """Tests de get_total_count() — retourne le nombre total d'enregistrements."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_retourne_total_correct(self, mock_db, mock_str_to_class):
        from app.main.services.GenericService import get_total_count
        mock_str_to_class.return_value = MagicMock()
        mock_db.session.query.return_value.count.return_value = 42

        result, status = get_total_count({'classe': 'generic.Utilisateur'})

        self.assertTrue(result['success'])
        self.assertEqual(result['total'], 42)
        self.assertEqual(status, 200)

    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_total_zero(self, mock_db, mock_str_to_class):
        from app.main.services.GenericService import get_total_count
        mock_str_to_class.return_value = MagicMock()
        mock_db.session.query.return_value.count.return_value = 0

        result, status = get_total_count({'classe': 'generic.Groupe'})

        self.assertEqual(result['total'], 0)
        self.assertTrue(result['success'])

    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_structure_reponse_complete(self, mock_db, mock_str_to_class):
        from app.main.services.GenericService import get_total_count
        mock_str_to_class.return_value = MagicMock()
        mock_db.session.query.return_value.count.return_value = 7

        result, status = get_total_count({'classe': 'generic.Droit'})

        self.assertIn('success', result)
        self.assertIn('total', result)
        self.assertEqual(status, 200)


# ─────────────────────────────────────────────────────────────────────────────
# 6. save_new — création d'un nouvel enregistrement
# ─────────────────────────────────────────────────────────────────────────────

class TestSaveNew(unittest.TestCase):
    """Tests de save_new() — insertion d'un nouvel élément en base."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.GenericSchema')
    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_enregistrement_reussi(self, mock_db, mock_str_class, mock_schema, mock_trace):
        from app.main.services.GenericService import save_new

        mock_instance = MagicMock()
        mock_instance.__str__ = lambda s: "MockGroupe"
        mock_classe = MagicMock(return_value=mock_instance)
        mock_str_class.return_value = mock_classe
        mock_schema.return_value.add_schema.return_value.Schema.return_value.dump.return_value = {}
        mock_db.session.add = MagicMock()
        mock_db.session.commit = MagicMock()

        params = {'classe': 'generic.Groupe', 'nom': 'Admins', 'lastUserId': '1'}
        result = save_new(params)

        self.assertTrue(result['success'])
        self.assertIn('message', result)
        mock_db.session.add.assert_called_once()
        mock_db.session.commit.assert_called_once()

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.GenericSchema')
    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_erreur_db_retourne_echec(self, mock_db, mock_str_class, mock_schema, mock_trace):
        from app.main.services.GenericService import save_new

        mock_str_class.return_value = MagicMock()
        mock_schema.return_value.add_schema.return_value.Schema.return_value = MagicMock()
        mock_db.session.add.side_effect = Exception("Contrainte d'intégrité")

        params = {'classe': 'generic.Groupe', 'nom': 'Doublon', 'lastUserId': '1'}
        result = save_new(params)

        self.assertFalse(result['success'])

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.save_infos_utilisateur')
    @patch('app.main.services.GenericService.GenericSchema')
    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_nouvel_utilisateur_appelle_save_infos(self, mock_db, mock_str_class,
                                                    mock_schema, mock_save_infos, mock_trace):
        from app.main.services.GenericService import save_new

        mock_instance = MagicMock()
        mock_instance.__str__ = lambda s: "Utilisateur Test"
        mock_str_class.return_value = MagicMock(return_value=mock_instance)
        mock_schema.return_value.add_schema.return_value.Schema.return_value.dump.return_value = {}

        params = {'classe': 'generic.Utilisateur', 'nom': 'Dupont', 'lastUserId': '1'}
        save_new(params)

        mock_save_infos.assert_called_once_with(mock_instance)


# ─────────────────────────────────────────────────────────────────────────────
# 7. save_update — mise à jour d'un enregistrement existant
# ─────────────────────────────────────────────────────────────────────────────

class TestSaveUpdate(unittest.TestCase):
    """Tests de save_update() — modification d'un élément existant."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.save_changes')
    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_modification_element_existant(self, mock_db, mock_str_class, mock_save, mock_trace):
        from app.main.services.GenericService import save_update

        mock_item = MagicMock()
        mock_item.__str__ = lambda s: "Groupe existant"
        mock_str_class.return_value = MagicMock()
        mock_db.session.query.return_value.filter_by.return_value.first.return_value = mock_item

        params = {'classe': 'generic.Groupe', 'id': '1', 'nom': 'Nouveau Nom', 'lastUserId': '1'}
        result = save_update(params)

        self.assertTrue(result['success'])
        mock_save.assert_called()

    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_element_introuvable_retourne_succes(self, mock_db, mock_str_class):
        """save_update retourne {'success': True} même si l'élément n'existe pas."""
        from app.main.services.GenericService import save_update

        mock_str_class.return_value = MagicMock()
        mock_db.session.query.return_value.filter_by.return_value.first.return_value = None

        params = {'classe': 'generic.Groupe', 'id': '9999', 'nom': 'Inconnu', 'lastUserId': '1'}
        result = save_update(params)

        self.assertTrue(result['success'])

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.save_changes')
    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_erreur_lors_save_changes_retourne_echec(self, mock_db, mock_str_class,
                                                      mock_save, mock_trace):
        from app.main.services.GenericService import save_update

        mock_item = MagicMock()
        mock_item.__str__ = lambda s: "Item"
        mock_str_class.return_value = MagicMock()
        mock_db.session.query.return_value.filter_by.return_value.first.return_value = mock_item
        mock_save.side_effect = Exception("Erreur de sauvegarde")

        params = {'classe': 'generic.Groupe', 'id': '1', 'nom': 'Test', 'lastUserId': '1'}
        result = save_update(params)

        self.assertFalse(result['success'])


# ─────────────────────────────────────────────────────────────────────────────
# 8. delete — suppression d'enregistrement(s)
# ─────────────────────────────────────────────────────────────────────────────

class TestDelete(unittest.TestCase):
    """Tests de delete() — suppression d'un ou plusieurs éléments."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.remove_file_from_directory')
    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_suppression_un_element(self, mock_db, mock_str_class, mock_remove, mock_trace):
        from app.main.services.GenericService import delete

        mock_str_class.return_value = MagicMock()
        mock_db.session.commit = MagicMock()

        result = delete({'classe': 'generic.Groupe', 'ids': '5', 'lastUserId': '1'})

        self.assertTrue(result['success'])
        mock_remove.assert_called_once()

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.remove_file_from_directory')
    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_suppression_plusieurs_elements(self, mock_db, mock_str_class, mock_remove, mock_trace):
        from app.main.services.GenericService import delete

        mock_str_class.return_value = MagicMock()
        mock_db.session.commit = MagicMock()

        result = delete({'classe': 'generic.Groupe', 'ids': '1,2,3', 'lastUserId': '1'})

        self.assertTrue(result['success'])
        self.assertEqual(mock_remove.call_count, 3)

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.remove_file_from_directory')
    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_erreur_retourne_echec(self, mock_db, mock_str_class, mock_remove, mock_trace):
        from app.main.services.GenericService import delete

        mock_str_class.return_value = MagicMock()
        mock_remove.side_effect = Exception("Fichier verrouillé")

        result = delete({'classe': 'generic.Groupe', 'ids': '1', 'lastUserId': '1'})

        self.assertFalse(result['success'])


# ─────────────────────────────────────────────────────────────────────────────
# 9. get_id_utilisateur — authentification par login/mot de passe
# ─────────────────────────────────────────────────────────────────────────────

class TestGetIdUtilisateur(unittest.TestCase):
    """Tests de get_id_utilisateur() — retourne l'id ou '0'."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    @patch('app.main.services.GenericService.db')
    def test_credentials_valides_retourne_id(self, mock_db):
        from app.main.services.GenericService import get_id_utilisateur

        mock_user = MagicMock()
        mock_user.id = 42
        mock_user.check_password.return_value = True
        mock_db.session.query.return_value.filter_by.return_value.first.return_value = mock_user

        result = get_id_utilisateur({'login': 'alice', 'motDePasse': 'Secret1!'})

        self.assertEqual(result, '42')

    @patch('app.main.services.GenericService.db')
    def test_mauvais_mot_de_passe_retourne_zero(self, mock_db):
        from app.main.services.GenericService import get_id_utilisateur

        mock_user = MagicMock()
        mock_user.id = 42
        mock_user.check_password.return_value = False
        mock_db.session.query.return_value.filter_by.return_value.first.return_value = mock_user

        result = get_id_utilisateur({'login': 'alice', 'motDePasse': 'mauvais'})

        self.assertEqual(result, '0')

    @patch('app.main.services.GenericService.db')
    def test_utilisateur_inexistant_retourne_zero(self, mock_db):
        from app.main.services.GenericService import get_id_utilisateur

        mock_db.session.query.return_value.filter_by.return_value.first.return_value = None

        result = get_id_utilisateur({'login': 'inconnu', 'motDePasse': 'test'})

        self.assertEqual(result, '0')

    @patch('app.main.services.GenericService.db')
    def test_retourne_toujours_une_chaine(self, mock_db):
        from app.main.services.GenericService import get_id_utilisateur

        mock_user = MagicMock()
        mock_user.id = 7
        mock_user.check_password.return_value = True
        mock_db.session.query.return_value.filter_by.return_value.first.return_value = mock_user

        result = get_id_utilisateur({'login': 'bob', 'motDePasse': 'ok'})

        self.assertIsInstance(result, str)


# ─────────────────────────────────────────────────────────────────────────────
# 10. ajouter_elements / retirer_elements / reset_element — délégation
# ─────────────────────────────────────────────────────────────────────────────

class TestDelegationElements(unittest.TestCase):
    """
    Vérifie que ajouter_elements, retirer_elements et reset_element
    délèguent correctement à ajouter_ou_retirer_elements.
    """

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    PARAMS = {'maitreId': '1', 'maitre': 'generic.Profil',
              'details': 'droits', 'lastUserId': '1'}

    @patch('app.main.services.GenericService.ajouter_ou_retirer_elements')
    def test_ajouter_elements_appelle_sans_action_explicite(self, mock_fn):
        from app.main.services.GenericService import ajouter_elements
        mock_fn.return_value = ({'success': True}, 200)
        ajouter_elements(self.PARAMS)
        mock_fn.assert_called_once_with(self.PARAMS)

    @patch('app.main.services.GenericService.ajouter_ou_retirer_elements')
    def test_retirer_elements_appelle_avec_action_delete(self, mock_fn):
        from app.main.services.GenericService import retirer_elements
        mock_fn.return_value = ({'success': True}, 200)
        retirer_elements(self.PARAMS)
        mock_fn.assert_called_once_with(self.PARAMS, action='delete')

    @patch('app.main.services.GenericService.ajouter_ou_retirer_elements')
    def test_reset_element_appelle_avec_action_delete(self, mock_fn):
        from app.main.services.GenericService import reset_element
        mock_fn.return_value = ({'success': True}, 200)
        reset_element(self.PARAMS)
        mock_fn.assert_called_once_with(self.PARAMS, action='delete')


# ─────────────────────────────────────────────────────────────────────────────
# 11. ajouter_ou_retirer_elements — logique d'ajout/retrait dans une collection
# ─────────────────────────────────────────────────────────────────────────────

class TestAjouterOuRetirerElements(unittest.TestCase):
    """Tests de ajouter_ou_retirer_elements() — gestion des collections Many-to-Many."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def _build_mocks(self, mock_db, mock_str_class, collection, detail_id=10):
        mock_detail = MagicMock()
        mock_detail.id = detail_id

        mock_maitre = MagicMock()
        mock_maitre.droit_collection = collection

        mock_db.session.query.side_effect = [
            MagicMock(**{'filter_by.return_value.first.return_value': mock_maitre}),
            MagicMock(**{'filter_by.return_value.first.return_value': mock_detail}),
        ]
        mock_str_class.side_effect = [MagicMock(), MagicMock()]
        return mock_detail, mock_maitre

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.save_changes')
    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_ajout_element_reussi(self, mock_db, mock_str_class, mock_save, mock_trace):
        from app.main.services.GenericService import ajouter_ou_retirer_elements

        collection = []
        detail, _ = self._build_mocks(mock_db, mock_str_class, collection)

        params = {'maitreId': '1', 'maitre': 'generic.Profil',
                  'details': 'droits', 'detailsIds': '10', 'lastUserId': '1'}
        result, status = ajouter_ou_retirer_elements(params, action='add')

        self.assertTrue(result['success'])
        self.assertEqual(status, 200)
        self.assertIn(detail, collection)

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.save_changes')
    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_retrait_element_reussi(self, mock_db, mock_str_class, mock_save, mock_trace):
        from app.main.services.GenericService import ajouter_ou_retirer_elements

        detail_mock = MagicMock()
        detail_mock.id = 10
        collection = [detail_mock]

        mock_maitre = MagicMock()
        mock_maitre.droit_collection = collection

        mock_db.session.query.side_effect = [
            MagicMock(**{'filter_by.return_value.first.return_value': mock_maitre}),
            MagicMock(**{'filter_by.return_value.first.return_value': detail_mock}),
        ]
        mock_str_class.side_effect = [MagicMock(), MagicMock()]

        params = {'maitreId': '1', 'maitre': 'generic.Profil',
                  'details': 'droits', 'detailsIds': '10', 'lastUserId': '1'}
        result, status = ajouter_ou_retirer_elements(params, action='delete')

        self.assertTrue(result['success'])
        self.assertNotIn(detail_mock, collection)

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.save_changes')
    @patch('app.main.services.GenericService.str_to_class')
    @patch('app.main.services.GenericService.db')
    def test_echec_save_changes_retourne_succes_false(self, mock_db, mock_str_class,
                                                       mock_save, mock_trace):
        from app.main.services.GenericService import ajouter_ou_retirer_elements

        collection = []
        self._build_mocks(mock_db, mock_str_class, collection)
        mock_save.side_effect = Exception("Contrainte FK")

        params = {'maitreId': '1', 'maitre': 'generic.Profil',
                  'details': 'droits', 'detailsIds': '10', 'lastUserId': '1'}
        result, status = ajouter_ou_retirer_elements(params, action='add')

        self.assertFalse(result['success'])


# ─────────────────────────────────────────────────────────────────────────────
# 12. reinitialiser_MDP_utilisateur — réinitialisation de mot de passe
# ─────────────────────────────────────────────────────────────────────────────

class TestReinitialiserMDP(unittest.TestCase):
    """Tests de reinitialiser_MDP_utilisateur() — reset du mot de passe par email."""

    def setUp(self):
        self.app = _create_test_app()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.save_changes')
    @patch('app.main.services.GenericService.generer_mot_aleatoir')
    @patch('app.main.services.GenericService.db')
    def test_reinitialisation_reussie(self, mock_db, mock_generer, mock_save, mock_trace):
        from app.main.services.GenericService import reinitialiser_MDP_utilisateur

        mock_user = MagicMock()
        mock_user.getNoms.return_value = "Alice Dupont"
        mock_user.Send_Mail_New_Password.return_value = True
        mock_db.session.query.return_value.filter_by.return_value.first.return_value = mock_user
        mock_generer.return_value = 'NouveauP1!'

        result = reinitialiser_MDP_utilisateur({'id': '1', 'lastUserId': '1'})

        self.assertTrue(result['success'])
        self.assertEqual(mock_user.motDePasse, 'NouveauP1!')
        mock_save.assert_called_once()

    @patch('app.main.services.GenericService.generer_mot_aleatoir')
    @patch('app.main.services.GenericService.db')
    def test_echec_envoi_mail_retourne_echec(self, mock_db, mock_generer):
        from app.main.services.GenericService import reinitialiser_MDP_utilisateur

        mock_user = MagicMock()
        mock_user.Send_Mail_New_Password.return_value = False
        mock_db.session.query.return_value.filter_by.return_value.first.return_value = mock_user
        mock_generer.return_value = 'NouveauP1!'

        result = reinitialiser_MDP_utilisateur({'id': '1', 'lastUserId': '1'})

        self.assertFalse(result['success'])

    @patch('app.main.services.GenericService.save_trace')
    @patch('app.main.services.GenericService.save_changes')
    @patch('app.main.services.GenericService.generer_mot_aleatoir')
    @patch('app.main.services.GenericService.db')
    def test_mot_de_passe_bien_assigne(self, mock_db, mock_generer, mock_save, mock_trace):
        from app.main.services.GenericService import reinitialiser_MDP_utilisateur

        mock_user = MagicMock()
        mock_user.Send_Mail_New_Password.return_value = True
        mock_db.session.query.return_value.filter_by.return_value.first.return_value = mock_user
        mock_generer.return_value = 'Abc12!xy'

        reinitialiser_MDP_utilisateur({'id': '3', 'lastUserId': '1'})

        self.assertEqual(mock_user.motDePasse, 'Abc12!xy')


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    unittest.main(verbosity=2)
