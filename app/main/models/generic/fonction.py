from ... import Base,ma

class Fonction(Base):
    __tablename__ = "generic_fonction"

    
    def __repr__(self):
        return "[ Fonction ] '{}'".format(self.libelle)
 
