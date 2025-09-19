from ... import Base

class TypeCourrierArrivee(Base):
    """ Modèle TypeCourrierArrivee"""
    __tablename__ = "gec_type_courrier_arrivee"

    def __repr__(self):
        return "[ TypeCourrierArrivee '{}' ]".format(self.code)



