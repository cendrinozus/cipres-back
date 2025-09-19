from ... import Base,relationship
from app.main.models.ged.meuble import Meuble

class Salle(Base):
    __tablename__="ged_salle"

    meuble_collection=relationship("Meuble")

    def __repr__(self):
        return f"[ Meuble ] {self.code}"