from ... import Base

class Armoire(Base):
    """ Modèle Armoire"""
    __tablename__ = "gec_armoire"

    def __repr__(self):
        return "[ Armoire '{}' ]".format(self.code)



