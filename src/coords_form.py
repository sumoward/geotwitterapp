from wtforms import FloatField, Form
from wtforms.validators import InputRequired, NumberRange


class CoordsForm(Form):
    latitude = FloatField("Latitude", validators=[InputRequired(), NumberRange(-90, 90)])
    longitude = FloatField("Longitude", validators=[InputRequired(), NumberRange(-180, 180)])
