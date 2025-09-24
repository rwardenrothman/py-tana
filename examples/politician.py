from py_tana.models.fields import UrlField, TextField
from py_tana.models.supertags import SuperTag


class Politician(SuperTag):
    supertag_id = '9fKmHOiGojt8'

    endorsements: str = TextField(attribute_id='aOkBTG5nGnZc')
    campaign_website: str = UrlField(attribute_id='KF_DGaIa7Sio')
