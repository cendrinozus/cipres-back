from ... import ma,Base, flask_bcrypt
from .groupe import Groupe
from .droit import Droit

class Sauvegarde(Base):
    """ Modèle Sauvegarde """
    __tablename__ = "generic_sauvegarde"
    def __repr__(self):
        return "[ Sauvegarde ] '{}'".format(self.chemin)
