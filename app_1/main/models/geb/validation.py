from ... import Base,ma

class Validation(Base):
    __tablename__ = "geb_validation"

    
    def __repr__(self):
        return "[ Validation ] '{}'".format(self.action)
 
