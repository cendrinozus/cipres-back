from ... import Base,ma

class SousRubrique(Base):
    __tablename__ = "gef_sous_rubrique"

    
    def __repr__(self):
        return "[ SousRubrique ] '{}'".format(self.libelle)
 
