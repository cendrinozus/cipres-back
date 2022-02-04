from app.main.models.GenericSchema import GenericSchema
from app.main.models.generic.droit import Droit
from ... import db,Base
import datetime
import jwt
from app.main.models.generic.liste_noire_jeton import ListeNoireJeton
from ...config import key

#from .profil import Profil
from sqlalchemy import text

class Utilisateur(Base):
    """ Modèle  Utilisateur """
    __tablename__ = "generic_utilisateur"

    
    #document = db.relationship("Document")

    def droits(self,ColonneAffichee=''):
        drts=db.session.query(Droit).from_statement(text(f'CALL psDroitsOfUtilisateur({self.id} )')
        ).all()
        d=[]
        #Si ColonneAffichee='ALL', on affiche toutes les colonnes, si C on affiche les code sinon code:menu
        if ColonneAffichee=='ALL':
            d=drts
        else:
            for droit in drts:
                d.append(droit.code if ColonneAffichee=='C' else  droit.code+":"+droit.menu)
     
        return d

    def check_password(self, password):
        return self.motDePasse==password

    def encode_auth_token(self, user_id):
        """
        Génération du jeton d\'authentification'
        :return: string
        """
        try:
            payload = {
                'exp': datetime.datetime.utcnow() + datetime.timedelta(days=1, seconds=5),
                'iat': datetime.datetime.utcnow(),
                'sub': user_id
            }
            return jwt.encode(
                payload,
                key,
                algorithm='HS256'
            )
        except Exception as e:
            return e


    @staticmethod  
    def decode_auth_token(auth_token):
        """
        Decode le jeton d\'authentification
        :param auth_token:
        :return: integer|string
        """
        try:
            payload = jwt.decode(auth_token, key)
            is_blacklisted_token = ListeNoireJeton.check_blacklist(auth_token)
            if is_blacklisted_token:
                return 'Jeton banni. Reconnectez-vous svp.'
            else:
                return payload['sub']
        except jwt.ExpiredSignatureError:
            return 'Signature expirée. Reconnectez-vous svp.'
        except jwt.InvalidTokenError:
            return 'Token invalide. Reconnectez-vous svp.'

    def __repr__(self):
        return "<User '{}'>".format(self.login)

    def getNoms(self):
        return f'{self.civilite} {self.nom} {self.prenoms}'

