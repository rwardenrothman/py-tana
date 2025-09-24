from py_tana.models.supertags import SuperTag
from py_tana.models.fields import DateField, IntField, NodeRefField
from py_tana.models.nodes import Node
from datetime import datetime

class ElectionMunicipalityOptions:
    BROOKLINE = Node(node_id='fP_f_e4UItoW')
    NORFOLK_COUNTY = Node(node_id='H_nbJzBrEIOI')
    MASSACHUSETTS = Node(node_id='JWfxWv8S_-NI')
    US = Node(node_id='g4K0FxUE1kx1')
    ALL = [Node(node_id='fP_f_e4UItoW'), Node(node_id='H_nbJzBrEIOI'), Node(node_id='JWfxWv8S_-NI'), Node(node_id='g4K0FxUE1kx1')]


class Election(SuperTag):
    supertag_id = '_g_RBmNtz4ML'

    municipality: Node | list[Node] = NodeRefField(attribute_id='WJBwGjH7RYUr')
    position: Node | list[Node] = NodeRefField(attribute_id='GMHA_WJbdW67')
    max_votes: int | list[int] = IntField(attribute_id='1gWvIn2IS75M')
    voted_for: Node | list[Node] = NodeRefField(attribute_id='sBdkud6hU3J5')
    other_candidates: Node | list[Node] = NodeRefField(attribute_id='Ilfzy8KuHX1_')
    year: datetime | list[datetime] = DateField(attribute_id='bZ7xK1PE4lkb')
    term_yrs: int | list[int] = IntField(attribute_id='rCvdrO7wXyRR')
    winner: Node | list[Node] = NodeRefField(attribute_id='kowontFr9g9N')
