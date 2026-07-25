import enum


class Sex(str, enum.Enum):
    feminino = "feminino"
    masculino = "masculino"
    outro = "outro"


class Goal(str, enum.Enum):
    ganhar_massa = "ganhar-massa"
    emagrecer = "emagrecer"
    manter_peso = "manter-peso"


class ActivityLevel(str, enum.Enum):
    sedentario = "sedentario"
    moderado = "moderado"
    atleta = "atleta"


class Budget(str, enum.Enum):
    baixo = "baixo"
    medio = "medio"
    alto = "alto"
