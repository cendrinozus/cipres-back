from ... import Base,ma

class Rubrique(Base):
    __tablename__ = "gef_rubrique"

    
    def __repr__(self):
        return "[ Rubrique ] '{}'".format(self.libelle)
 
