from ... import Base

class SousTypeCourrierArrivee(Base):
    """ Modèle SousTypeCourrierArrivee"""
    __tablename__ = "gec_sous_type_courrier_arrivee"

    def __repr__(self):
        return "[ SousTypeCourrierArrivee '{}' ]".format(self.code)



