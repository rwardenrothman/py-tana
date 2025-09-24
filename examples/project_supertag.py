from py_tana.models.supertags import SuperTag
from py_tana.models.fields import CheckboxField, DateField, NodeRefField, TextField
from py_tana.models.nodes import Node
class ProjectAreaTanarianBrainOptions:
    HEALTH = Node(node_id='doyFEPMZozhD')
    CAREER = Node(node_id='oUNp_mOHxVE_')
    HOUSEHOLD = Node(node_id='nJB_xIojhzz0')
    FAMILY = Node(node_id='3T6z2C213KIk')
    COOKING = Node(node_id='Z7hS1JrMK98S')
    SOCIAL = Node(node_id='8m5ZiNoN1qdq')
    PARENTING = Node(node_id='m9AnSEeNBsbq')
    FINANCIAL = Node(node_id='KabtSEyuX79V')
    ALL = [Node(node_id='doyFEPMZozhD'), Node(node_id='oUNp_mOHxVE_'), Node(node_id='nJB_xIojhzz0'), Node(node_id='3T6z2C213KIk'), Node(node_id='Z7hS1JrMK98S'), Node(node_id='8m5ZiNoN1qdq'), Node(node_id='m9AnSEeNBsbq'), Node(node_id='KabtSEyuX79V')]

class ProjectServesGoalOptions:
    SLEEP_BETTER = Node(node_id='J7vXaUSVVnqw')
    KEEP_A_TIDY_HOUSE = Node(node_id='KT6Jop8x2yVx')
    COOK_DINNER_5_NIGHTS_WEEK = Node(node_id='mJghfNygkwls')
    FIND_A_NEW_JOB = Node(node_id='idIg-HIsgPBd')
    START_A_JOURNALING_HABIT = Node(node_id='gs_nSIMlhk-i')
    IMPROVE_PERSONAL_HYGIENE = Node(node_id='yiMT1O5zgdrj')
    START_A_GTD_HABIT_IN_TANA = Node(node_id='jWHs76RGY8h1')
    ALL = [Node(node_id='J7vXaUSVVnqw'), Node(node_id='KT6Jop8x2yVx'), Node(node_id='mJghfNygkwls'), Node(node_id='idIg-HIsgPBd'), Node(node_id='gs_nSIMlhk-i'), Node(node_id='yiMT1O5zgdrj'), Node(node_id='jWHs76RGY8h1')]

class ProjectProjectStatusOptions:
    IN_BACKLOG = Node(node_id='Ak0Kx_MICMUu')
    IN_PROGRESS = Node(node_id='qj93AfqZxoyX')
    IN_PROGRESS_PRIORITY = Node(node_id='jogqfFTYyXCd')
    DELAYED = Node(node_id='KY1wIxb54Tz8')
    DONE = Node(node_id='SpzseTo5o3Sn')
    DROPPED = Node(node_id='tigKma6Hy69j')
    SOMEDAY_MAYBE = Node(node_id='7_jfxbb9xSZt')
    STANDING_PROJECT = Node(node_id='6YFlBlzOZZwo')
    PAUSED = Node(node_id='j4-Sp42CxFxo')
    PARENT_PROJECT = Node(node_id='ffiB2Hgnq0p1')
    OUTSOURCED = Node(node_id='jixDViHxY1RE')
    ALL = [Node(node_id='Ak0Kx_MICMUu'), Node(node_id='qj93AfqZxoyX'), Node(node_id='jogqfFTYyXCd'), Node(node_id='KY1wIxb54Tz8'), Node(node_id='SpzseTo5o3Sn'), Node(node_id='tigKma6Hy69j'), Node(node_id='7_jfxbb9xSZt'), Node(node_id='6YFlBlzOZZwo'), Node(node_id='j4-Sp42CxFxo'), Node(node_id='ffiB2Hgnq0p1'), Node(node_id='jixDViHxY1RE')]


class Project(SuperTag):
    supertag_id = 'YEcSg_hFHyYj'

    area_tanarian_brain: Node | list[Node] = NodeRefField(attribute_id='fiHeFG38qK4G')
    priority_project: bool | list[bool] = CheckboxField(attribute_id='7aXHVvWZqYx5')
    serves_goal: Node | list[Node] = NodeRefField(attribute_id='5t6mR4ZA9WVX')
    project_status: Node | list[Node] = NodeRefField(attribute_id='4WAC4s9LJKUz')
    subproject_of: str | list[str] = TextField(attribute_id='NsV3Xnn7-eOJ')
    due_date: str | list[str] = DateField(attribute_id='SYS_A61')
    next_actions: str | list[str] = TextField(attribute_id='m9N3pUxdEibI')
