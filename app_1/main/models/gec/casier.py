from ... import Base

class Casier(Base):
    """ Modèle Casier"""
    __tablename__ = "gec_casier"

    def __repr__(self):
        return "[ Casier '{}' ]".format(self.code)



