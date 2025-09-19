from ... import Base,ma

class Etat(Base):
    __tablename__ = "generic_etat"



    def __repr__(self):
        return "[ Etat ] '{}'".format(self.libelle)
 
