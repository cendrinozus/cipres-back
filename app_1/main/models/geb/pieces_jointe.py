from ... import Base,ma

class PiecesJointe(Base):
    __tablename__ = "geb_pieces_jointe"

    
    def __repr__(self):
        return "[ PiecesJointe ] '{}'".format(self.libelle)
 
