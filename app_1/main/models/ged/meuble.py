from ... import Base, relationship
from app.main.models.ged.etagere import Etagere

class Meuble(Base):
    """ Modèle Meuble"""
    __tablename__ = "ged_meuble"
    etagere_collection=relationship('Etagere')

    def __repr__(self):
        return "[ Meuble '{}' ]".format(self.code)



