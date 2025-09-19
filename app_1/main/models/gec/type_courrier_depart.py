from ... import Base

class TypeCourrierDepart(Base):
    """ Modèle TypeCourrierDepart"""
    __tablename__ = "gec_type_courrier_depart"

    def __repr__(self):
        return "[ TypeCourrierDepart '{}' ]".format(self.code)



