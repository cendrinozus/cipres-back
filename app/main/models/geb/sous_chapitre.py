from ... import Base,ma

class SousChapitre(Base):
    __tablename__ = "geb_sous_chapitre"

    
    def __repr__(self):
        return "[ SousChapitre ] '{}'".format(self.libelle)
 
