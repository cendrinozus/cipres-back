from ... import Base

class Interim(Base):
    """ Modèle Interim """
    __tablename__ = "generic_interim"

    

    def __repr__(self):
        return "[ Interim ] '{}'".format(self.reference)
    
