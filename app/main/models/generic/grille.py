from ... import Base

class Grille(Base):
    """ Modèle Grille """
    __tablename__ = "generic_grille"

    

    def __repr__(self):
        return "<Grille '{}'>".format(self.libelle)
    
