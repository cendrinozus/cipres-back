from ... import Base
import datetime


class ListeNoireJeton(Base):
    """
    Modèle pour le stockage des tokens JWT
    """
    __tablename__ = 'generic_liste_noire_jeton'


    def __init__(self, token):
        self.token = token
        self.blacklisted_on = datetime.datetime.now()

    def __repr__(self):
        return '[id: token: ] {}'.format(self.token)

    @staticmethod
    def check_blacklist(auth_token):
        # check whether auth token has been blacklisted
        res = ListeNoireJeton.query.filter_by(token=str(auth_token)).first()
        if res:
            return True
        else:
            return False