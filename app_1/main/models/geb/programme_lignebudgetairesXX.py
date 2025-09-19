from ... import Base


class ProgrammeLignebudgetaires(Base):
    __tablename__ = "geb_programme_lignebudgetaires"

    def __repr__(self):
        return "[ ProgrammeLignebudgetaires ] '{}'".format(self.montant)
 
