from ... import Base, relationship
from .conteneur import Conteneur

class Compartiment(Base):
    """ Modèle _Compartiment """
    __tablename__ = "ged_compartiment"

    conteneur_collection = relationship("Conteneur")
    def __repr__(self):
        return "<Compartiment '{}'>".format(self.code)
    
