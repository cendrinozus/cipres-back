from ... import Base

class AideFaq(Base):
    """ Modèle AideFaq """
    __tablename__ = "generic_aide_faq"


    def __repr__(self):
        return "[ AideFaq ] '{}'".format(self.question)
    
