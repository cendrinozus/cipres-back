from ... import Base,ma

class Besoin(Base):
    __tablename__ = "geb_besoin"

    
    def __repr__(self):
        return "[ Besoin ] '{}'".format(self.libelle)
 
