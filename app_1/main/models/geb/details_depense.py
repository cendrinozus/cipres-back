from ... import Base


class DetailsDepense(Base):
    __tablename__ = "geb_details_depense"

    def __repr__(self):
        return "[ Depense ] '{}'".format(self.designation)
 
