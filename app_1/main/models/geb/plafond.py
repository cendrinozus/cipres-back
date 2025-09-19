from ... import Base,ma

class Plafond(Base):
    __tablename__ = "geb_plafond"

    
    def __repr__(self):
        return "[ Plafond ] '{}'".format(self.montant)
 
