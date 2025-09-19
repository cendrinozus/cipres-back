from ... import Base


class LignePlanStrategique(Base):
    __tablename__ = "geb_ligne_plan_strategique"

    def __repr__(self):
        return "[ LignePlanStrategique ] '{}'".format(self.objectif)
 
