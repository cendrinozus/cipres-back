from ... import Base,ma

class Entite(Base):
    __tablename__ = "generic_entite"

    
    def __repr__(self):
        return "[ Entite ] '{}'".format(self.libelle)
 
