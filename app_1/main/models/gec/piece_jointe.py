from ... import Base

class PieceJointe(Base):
    """ Modèle Piece_jointe"""
    __tablename__ = "gec_piece_jointe"

    def __repr__(self):
        return "[ libelle '{}' ]".format(self.libelle)



