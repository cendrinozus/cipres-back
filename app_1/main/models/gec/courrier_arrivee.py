from ... import Base

class CourrierArrivee(Base):
    """ Modèle CourrierArrivee"""
    __tablename__ = "gec_courrier_arrivee"

    def __repr__(self):
        return "[ CourrierArrivee '{}' ]".format(self.reference)



