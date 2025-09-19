from ... import Base, relationship
from app.main.models.ged.compartiment import Compartiment

class Etagere(Base):
    """ Modèle Etagere"""
    __tablename__ = "ged_etagere"
    compartiment_collection=relationship('Compartiment')

    def __repr__(self):
        return "[ Etagère '{}' ]".format(self.matricule)
