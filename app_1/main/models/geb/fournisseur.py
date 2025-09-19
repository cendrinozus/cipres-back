from ... import Base,ma

class Fournisseur(Base):
    __tablename__ = "geb_fournisseur"

    
    def __repr__(self):
        return "[ Fournisseur ] '{}'".format(self.nom)
 
