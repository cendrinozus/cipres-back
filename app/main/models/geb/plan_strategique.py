from ... import Base,ma

class PlanStrategique(Base):
    __tablename__ = "geb_plan_strategique"

    
    def __repr__(self):
        return "[ PlanStrategique ] '{}'".format(self.libelle)
 
