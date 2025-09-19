from app.main import db
from app.main.models.generic.liste_noire_jeton import ListeNoireJeton


def save_token(token):
    blacklist_token = ListeNoireJeton(token=token)
    try:
        # insert the token
        db.session.add(blacklist_token)
        db.session.commit()
        response_object = {
            'success': True,
            'message': 'Déconnexion réussie.'
        }
        return response_object, 200
    except Exception as e:
        response_object = {
            'success': False,
            'message': e
        }
        return response_object, 200