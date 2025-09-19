from ... import Base


class ExecutionPlanStrategique(Base):
    __tablename__ = "geb_execution_plan_strategique"
    #execution plan strategique == plan d'action */

    def __repr__(self):
        return "[ ExecutionPlanStrategique ] '{}'".format(self.montantRealisation)
 
