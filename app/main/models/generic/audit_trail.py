from ... import Base

class Trace(Base):
    """ Modèle AuditTrail """
    __tablename__ = "generic_trace_"




    def __repr__(self):
        return "<AuditTrail '{}'>".format(self.nom)
