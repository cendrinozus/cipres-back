from ... import Base

class LotCourrier(Base):
    """ Modèle LotCourrier"""
    __tablename__ = "gec_lot_courrier"

    def __repr__(self):
        return "[ LotCourrier '{}' ]".format(self.reference)



