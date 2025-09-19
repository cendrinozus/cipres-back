from ... import Base,ma

class Balance(Base):
    __tablename__ = "gef_balance"

    
    def __repr__(self):
        return "[ Balance ] '{}'".format(self.code)
 
