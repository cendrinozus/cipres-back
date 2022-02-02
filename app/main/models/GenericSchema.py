from app.main import ma

class GenericSchema:
    def __init__(self,cls):
        self.cls=cls

    def add_schema(self):
        class Schema(ma.SQLAlchemyAutoSchema):
            class Meta:
                model = self.cls
        self.cls.Schema = Schema
        return self.cls
        
        