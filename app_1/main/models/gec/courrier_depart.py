from ... import Base

class CourrierDepart(Base):
    """ Modèle CourrierDepart"""
    __tablename__ = "gec_courrier_depart"

    def __repr__(self):
        return "[ CourrierDepart '{}' ]".format(self.reference)



