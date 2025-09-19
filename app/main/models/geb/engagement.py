from ... import Base


class Engagement(Base):
    __tablename__ = "geb_engagement"

    def __repr__(self):
        return "[ Engagement ] '{}'".format(self.cumulEngagement)
 
 