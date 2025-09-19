from ... import Base,db, relationship
from .conteneur import Conteneur

class Compartiment(Base):
    """ Modèle _Compartiment """
    __tablename__ = "ged_compartiment"

    conteneur_collection = relationship("Conteneur")
    def __repr__(self):
        return "[ Compartiment ] '{}'".format(self.code)
    def reorganiser(self):
        i=1
        self.conteneurs.sort(key=lambda conteneur: conteneur.positionDansCompartiment)
        for conteneur in self.conteneur_collection:
            conteneur.positionDansCompartiment=i
            db.session.merge(conteneur)
            i=i+1
        self.prochainePositionLibre=i
        db.session.merge(self)
        db.session.commit()
        #db.session.self.save()"""

    
