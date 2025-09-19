from ... import Base,ma

class Poste(Base):
    __tablename__ = "gef_poste"

    
    def __repr__(self):
        return "[ code ] '{}'".format(self.code)
 
