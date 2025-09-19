from ... import Base

class Menu(Base):
    """ Modèle Menu """
    __tablename__ = "generic_menu"

    def __repr__(self):
        return "[ Menu ] '{}'".format(self.id)

