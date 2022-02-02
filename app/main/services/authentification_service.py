from app.main.models.generic.utilisateur import Utilisateur,db
from ..services.authentification_liste_noire_service import save_token
#from sqlalchemy import and_,or_


class Auth:

    @staticmethod
    def login(data):
        try:
            # fetch the user data
           
            user = db.session.query(Utilisateur).filter_by(login=data.get('login')).first()
            if user and user.check_password(data.get('motDePasse')):
                response_object = {
                        'success': True,
                        'id':user.id,
                        'nom':user.nom,
                        'prenoms':user.prenoms,
                        'suspendu':user.suspendu,
                        'droits':user.droits(),
                        'message': 'Authentification réussie.',
                        #'Authorization': auth_token.decode()
                    }
                return response_object, 200
                    
            else:
                response_object = {
                    'success': False,
                    'message': 'login ou mot de passe erronés.'
                }
                return response_object, 401

        except Exception as e:
            print(e)
            response_object = {
                'success': False,
                'message': 'Réessayer'
            }
            return response_object, 500

    @staticmethod
    def logout(data):
        if data:
            auth_token = data.split(" ")[1]
        else:
            auth_token = ''
        if auth_token:
            resp = Utilisateur.decode_auth_token(auth_token)
            if not isinstance(resp, str):
                # mark the token as blacklisted
                return save_token(token=auth_token)
            else:
                response_object = {
                    'success': False,
                    'message': resp
                }
                return response_object, 401
        else:
            response_object = {
                'success': False,
                'message': 'Jeton d\'authentification non valide.'
            }
            return response_object, 403
