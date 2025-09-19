from ... import Base

class Cconteneur(Base):
    """ Modèle Cconteneur"""
    __tablename__ = "gec_cconteneur"

    def __repr__(self):
        return "[ Cconteneur '{}' ]".format(self.code)



