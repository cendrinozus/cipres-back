from ... import Base,ma

class Programme(Base):
    __tablename__ = "geb_programme"

    
    def __repr__(self):
        return "[ Programme ] '{}'".format(self.nom)
 
