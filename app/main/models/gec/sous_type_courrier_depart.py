from ... import Base

class SousTypeCourrierDepart(Base):
    """ Modèle SousTypeCourrierDepart"""
    __tablename__ = "gec_sous_type_courrier_depart"

    def __repr__(self):
        return "[ SousTypeCourrierDepart '{}' ]".format(self.code)



