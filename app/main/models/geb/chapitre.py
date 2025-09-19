from ... import Base,ma

class Chapitre(Base):
    __tablename__ = "geb_chapitre"

    
    def __repr__(self):
        return "[ Chapitre ] '{}'".format(self.libelle)
 
