from ... import Base

class Palette(Base):
    """ Modèle Palette"""
    __tablename__ = "gec_palette"

    def __repr__(self):
        return "[ Palette '{}' ]".format(self.code)



