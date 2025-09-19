from ... import Base,ma

class Banque(Base):
    __tablename__ = "geb_banque"

    
    def __repr__(self):
        return "[ Banque ] '{}'".format(self.libelle)
 
