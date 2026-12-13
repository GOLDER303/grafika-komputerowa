#!/usr/bin/env python3
import math
import sys
from typing import Any

from glfw.GLFW import (
    GLFW_KEY_DOWN,
    GLFW_KEY_ESCAPE,
    GLFW_KEY_N,
    GLFW_KEY_TAB,
    GLFW_KEY_UP,
    GLFW_MOUSE_BUTTON_LEFT,
    GLFW_MOUSE_BUTTON_MIDDLE,
    GLFW_MOUSE_BUTTON_RIGHT,
    GLFW_PRESS,
    GLFW_REPEAT,
    GLFW_TRUE,
    glfwCreateWindow,
    glfwGetTime,
    glfwInit,
    glfwMakeContextCurrent,
    glfwPollEvents,
    glfwSetCursorPosCallback,
    glfwSetFramebufferSizeCallback,
    glfwSetKeyCallback,
    glfwSetMouseButtonCallback,
    glfwSetWindowShouldClose,
    glfwSwapBuffers,
    glfwSwapInterval,
    glfwTerminate,
    glfwWindowShouldClose,
)
from OpenGL.GL import (
    GL_AMBIENT,
    GL_COLOR_BUFFER_BIT,
    GL_CONSTANT_ATTENUATION,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    GL_DIFFUSE,
    GL_FRONT,
    GL_LIGHT0,
    GL_LIGHT1,
    GL_LIGHTING,
    GL_LINEAR_ATTENUATION,
    GL_LINES,
    GL_MODELVIEW,
    GL_POSITION,
    GL_PROJECTION,
    GL_QUADRATIC_ATTENUATION,
    GL_SHININESS,
    GL_SMOOTH,
    GL_SPECULAR,
    GL_TRIANGLES,
    glBegin,
    glClear,
    glClearColor,
    glColor3f,
    glDisable,
    glEnable,
    glEnd,
    glFlush,
    glLightf,
    glLightfv,
    glLoadIdentity,
    glMaterialf,
    glMaterialfv,
    glMatrixMode,
    glNormal3fv,
    glPopMatrix,
    glPushMatrix,
    glRotatef,
    glShadeModel,
    glTranslatef,
    glVertex3f,
    glVertex3fv,
    glViewport,
)
from OpenGL.GLU import (
    GLU_FILL,
    GLU_LINE,
    gluDeleteQuadric,
    gluLookAt,
    gluNewQuadric,
    gluPerspective,
    gluQuadricDrawStyle,
    gluSphere,
)

# Typy pomocnicze.
# Okno GLFW to wskaźnik ctypes - nie ma stabilnego, publicznego typu do adnotacji.
Window = Any
Quadric = Any
Vec3 = list[float]
Vec4 = list[float]

viewer: Vec3 = [0.0, 0.0, 10.0]

theta: float = 0.0
pix2angle: float = 1.0

left_mouse_button_pressed: bool = False
mouse_x_pos_old: float = 0.0
delta_x: float = 0.0

mat_ambient: Vec4 = [1.0, 1.0, 1.0, 1.0]
mat_diffuse: Vec4 = [1.0, 1.0, 1.0, 1.0]
mat_specular: Vec4 = [1.0, 1.0, 1.0, 1.0]
mat_shininess: float = 20.0

light_ambient: Vec4 = [0.1, 0.1, 0.0, 1.0]
light_diffuse: Vec4 = [0.8, 0.8, 0.0, 1.0]
light_specular: Vec4 = [1.0, 1.0, 1.0, 1.0]
light_position: Vec4 = [0.0, 0.0, 10.0, 1.0]

light1_ambient: Vec4 = [0.0, 0.0, 0.1, 1.0]
light1_diffuse: Vec4 = [0.0, 0.0, 0.8, 1.0]
light1_specular: Vec4 = [1.0, 1.0, 1.0, 1.0]
light1_position: Vec4 = [10.0, 0.0, 0.0, 1.0]

att_constant: float = 1.0
att_linear: float = 0.05
att_quadratic: float = 0.001


LIGHT_COMPONENT_NAMES: tuple[str, ...] = ("ambient", "diffuse", "specular")
LIGHT_COMPONENT_IDS: tuple[int, ...] = (GL_AMBIENT, GL_DIFFUSE, GL_SPECULAR)
CHANNEL_NAMES: tuple[str, ...] = ("R", "G", "B")
COLOR_STEP: float = 0.1

light_components: list[Vec4] = [light_ambient, light_diffuse, light_specular]

# 0..8: ambient R,G,B, diffuse R,G,B, specular R,G,B
selected_index: int = 0


# Kwadryka tworzona raz (po utworzeniu kontekstu GL), a nie w każdej klatce.
sphere_quadric: Quadric = None


LIGHT_ORBIT_RADIUS: float = 8.0
LIGHT_IDS: tuple[int, ...] = (GL_LIGHT0, GL_LIGHT1)
LIGHT_MARKER_COLORS: tuple[Vec3, ...] = ([1.0, 1.0, 0.0], [0.3, 0.3, 1.0])

# kąty [rad] dla każdego światła: indeks 0 = GL_LIGHT0, indeks 1 = GL_LIGHT1
light_theta: list[float] = [math.pi / 2, 0.0]  # azymut
light_phi: list[float] = [0.0, 0.0]  # elewacja

left_mouse_button_pressed: bool = False
right_mouse_button_pressed: bool = False

mouse_y_pos_old: float = 0.0
delta_y: float = 0.0

light_marker_quadric: Quadric = None


EGG_RESOLUTION: int = 30
# dwa trójkąty na pole siatki: przesunięcia (di, dj) ich narożników
EGG_TRIANGLE_CORNERS: tuple[tuple[int, int], ...] = (
    (0, 0),
    (1, 0),
    (0, 1),
    (1, 1),
    (0, 1),
    (1, 0),
)

# egg_grid[i][j] = (wierzchołek, wektor normalny)
egg_grid: list[list[tuple[Vec3, Vec3]]] = []

middle_mouse_button_pressed: bool = False


NORMAL_LENGTH: float = 0.7
NORMAL_COLOR: Vec3 = [0.0, 1.0, 0.0]

show_normals: bool = False


def startup() -> None:
    global sphere_quadric, light_marker_quadric

    update_viewport(None, 400, 400)
    glClearColor(0.0, 0.0, 0.0, 1.0)
    glEnable(GL_DEPTH_TEST)

    sphere_quadric = gluNewQuadric()
    gluQuadricDrawStyle(sphere_quadric, GLU_FILL)

    glMaterialfv(GL_FRONT, GL_AMBIENT, mat_ambient)
    glMaterialfv(GL_FRONT, GL_DIFFUSE, mat_diffuse)
    glMaterialfv(GL_FRONT, GL_SPECULAR, mat_specular)
    glMaterialf(GL_FRONT, GL_SHININESS, mat_shininess)

    glLightfv(GL_LIGHT0, GL_AMBIENT, light_ambient)
    glLightfv(GL_LIGHT0, GL_DIFFUSE, light_diffuse)
    glLightfv(GL_LIGHT0, GL_SPECULAR, light_specular)
    glLightfv(GL_LIGHT0, GL_POSITION, light_position)

    glLightf(GL_LIGHT0, GL_CONSTANT_ATTENUATION, att_constant)
    glLightf(GL_LIGHT0, GL_LINEAR_ATTENUATION, att_linear)
    glLightf(GL_LIGHT0, GL_QUADRATIC_ATTENUATION, att_quadratic)

    glLightfv(GL_LIGHT1, GL_AMBIENT, light1_ambient)
    glLightfv(GL_LIGHT1, GL_DIFFUSE, light1_diffuse)
    glLightfv(GL_LIGHT1, GL_SPECULAR, light1_specular)
    glLightfv(GL_LIGHT1, GL_POSITION, light1_position)

    glLightf(GL_LIGHT1, GL_CONSTANT_ATTENUATION, att_constant)
    glLightf(GL_LIGHT1, GL_LINEAR_ATTENUATION, att_linear)
    glLightf(GL_LIGHT1, GL_QUADRATIC_ATTENUATION, att_quadratic)

    glShadeModel(GL_SMOOTH)
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glEnable(GL_LIGHT1)

    light_marker_quadric = gluNewQuadric()
    gluQuadricDrawStyle(light_marker_quadric, GLU_LINE)

    build_egg()


def shutdown() -> None:
    global sphere_quadric, light_marker_quadric

    if sphere_quadric is not None:
        gluDeleteQuadric(sphere_quadric)
        sphere_quadric = None

    if light_marker_quadric is not None:
        gluDeleteQuadric(light_marker_quadric)
        light_marker_quadric = None


def print_selected_component() -> None:
    component_index, channel_index = divmod(selected_index, len(CHANNEL_NAMES))
    value = light_components[component_index][channel_index]
    print(
        f"{LIGHT_COMPONENT_NAMES[component_index]} "
        + f"{CHANNEL_NAMES[channel_index]} = {value:.1f}"
    )


def change_selected_component(step: float) -> None:
    component_index, channel_index = divmod(selected_index, len(CHANNEL_NAMES))
    color = light_components[component_index]

    new_value = color[channel_index] + step
    color[channel_index] = min(1.0, max(0.0, round(new_value, 1)))

    glLightfv(GL_LIGHT0, LIGHT_COMPONENT_IDS[component_index], color)
    print_selected_component()


def get_light_position(light_index: int) -> Vec4:
    theta_angle = light_theta[light_index]
    phi_angle = light_phi[light_index]
    return [
        LIGHT_ORBIT_RADIUS * math.cos(theta_angle) * math.cos(phi_angle),
        LIGHT_ORBIT_RADIUS * math.sin(phi_angle),
        LIGHT_ORBIT_RADIUS * math.sin(theta_angle) * math.cos(phi_angle),
        1.0,
    ]


def egg_point(u: float, v: float) -> tuple[Vec3, Vec3]:
    cos_v = math.cos(math.pi * v)
    sin_v = math.sin(math.pi * v)

    radius = -90 * u**5 + 225 * u**4 - 270 * u**3 + 180 * u**2 - 45 * u
    radius_u = -450 * u**4 + 900 * u**3 - 810 * u**2 + 360 * u - 45
    height = 160 * u**4 - 320 * u**3 + 160 * u**2 - 5
    height_u = 640 * u**3 - 960 * u**2 + 320 * u

    vertex: Vec3 = [radius * cos_v, height, radius * sin_v]

    # pochodne cząstkowe (slajd 15)
    x_u = radius_u * cos_v
    x_v = -math.pi * radius * sin_v
    y_u = height_u
    y_v = 0.0
    z_u = radius_u * sin_v
    z_v = math.pi * radius * cos_v

    # iloczyn wektorowy (slajd 14)
    normal: Vec3 = [
        y_u * z_v - z_u * y_v,
        z_u * x_v - x_u * z_v,
        x_u * y_v - y_u * x_v,
    ]

    length = math.hypot(*normal)
    if length < 1e-9:
        # Bieguny (u = 0, 0.5, 1): promień = 0, więc wzór daje wektor zerowy.
        # Czubek jajka (u = 0.5) patrzy w górę, spód (u = 0 i 1) w dół.
        return vertex, [0.0, 1.0 if abs(u - 0.5) < 0.25 else -1.0, 0.0]

    normal = [component / length for component in normal]

    # Wzór ze slajdu daje normalne na zewnątrz dla u < 0.5, a do środka dla u > 0.5 - instrukcja każe odwrócić drugą połowę
    if u > 0.5:
        normal = [-component for component in normal]

    return vertex, normal

    return vertex, normal


def build_egg() -> None:
    egg_grid.clear()
    for i in range(EGG_RESOLUTION):
        u = i / (EGG_RESOLUTION - 1)
        egg_grid.append(
            [egg_point(u, j / (EGG_RESOLUTION - 1)) for j in range(EGG_RESOLUTION)]
        )


def draw_egg() -> None:
    glBegin(GL_TRIANGLES)
    for i in range(EGG_RESOLUTION - 1):
        for j in range(EGG_RESOLUTION - 1):
            for di, dj in EGG_TRIANGLE_CORNERS:
                vertex, normal = egg_grid[i + di][j + dj]
                glNormal3fv(normal)
                glVertex3fv(vertex)
    glEnd()


def draw_egg_normals() -> None:
    glDisable(GL_LIGHTING)
    glColor3f(*NORMAL_COLOR)
    glBegin(GL_LINES)
    for row in egg_grid:
        for vertex, normal in row:
            glVertex3f(*vertex)
            glVertex3f(
                vertex[0] + NORMAL_LENGTH * normal[0],
                vertex[1] + NORMAL_LENGTH * normal[1],
                vertex[2] + NORMAL_LENGTH * normal[2],
            )
    glEnd()
    glEnable(GL_LIGHTING)


def render(current_time: float) -> None:
    global delta_x, delta_y, theta

    glClear(
        GL_COLOR_BUFFER_BIT
        | GL_DEPTH_BUFFER_BIT  # pyright: ignore[reportOperatorIssue]
    )
    glLoadIdentity()

    gluLookAt(viewer[0], viewer[1], viewer[2], 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)

    moving_light_index = -1
    if left_mouse_button_pressed:
        moving_light_index = 0
    elif right_mouse_button_pressed:
        moving_light_index = 1
    if middle_mouse_button_pressed:
        theta += delta_x * pix2angle

    if moving_light_index >= 0:
        light_theta[moving_light_index] -= math.radians(delta_x * 0.5 * pix2angle)
        light_phi[moving_light_index] -= math.radians(delta_y * 0.5 * pix2angle)

    delta_x = 0.0
    delta_y = 0.0

    for light_index, light_id in enumerate(LIGHT_IDS):
        position = get_light_position(light_index)
        glLightfv(light_id, GL_POSITION, position)

        glPushMatrix()
        glTranslatef(position[0], position[1], position[2])
        glDisable(GL_LIGHTING)
        glColor3f(*LIGHT_MARKER_COLORS[light_index])
        gluSphere(light_marker_quadric, 0.5, 6, 5)
        glEnable(GL_LIGHTING)
        glPopMatrix()

    # gluSphere(sphere_quadric, 3.0, 10, 10)

    glRotatef(theta, 0.0, 1.0, 0.0)
    draw_egg()

    if show_normals:
        draw_egg_normals()

    glFlush()


def update_viewport(window: Window, width: int, height: int) -> None:
    global pix2angle

    # Zminimalizowane okno zgłasza rozmiar 0 -> dzielenie przez zero.
    if width <= 0 or height <= 0:
        return

    pix2angle = 360.0 / width

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()

    gluPerspective(70, 1.0, 0.1, 300.0)

    if width <= height:
        glViewport(0, (height - width) // 2, width, width)
    else:
        glViewport((width - height) // 2, 0, height, height)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

def keyboard_key_callback(
    window: Window, key: int, scancode: int, action: int, mods: int
) -> None:
    global selected_index, show_normals

    if key == GLFW_KEY_ESCAPE and action == GLFW_PRESS:
        glfwSetWindowShouldClose(window, GLFW_TRUE)

    elif key == GLFW_KEY_TAB and action == GLFW_PRESS:
        selected_index = (selected_index + 1) % (
            len(LIGHT_COMPONENT_NAMES) * len(CHANNEL_NAMES)
        )
        print_selected_component()

    elif key == GLFW_KEY_UP and action in (GLFW_PRESS, GLFW_REPEAT):
        change_selected_component(COLOR_STEP)

    elif key == GLFW_KEY_DOWN and action in (GLFW_PRESS, GLFW_REPEAT):
        change_selected_component(-COLOR_STEP)
    elif key == GLFW_KEY_N and action == GLFW_PRESS:
        show_normals = not show_normals


def mouse_motion_callback(window: Window, x_pos: float, y_pos: float) -> None:
    global delta_x, delta_y, mouse_x_pos_old, mouse_y_pos_old

    delta_x += x_pos - mouse_x_pos_old
    delta_y += y_pos - mouse_y_pos_old
    mouse_x_pos_old = x_pos
    mouse_y_pos_old = y_pos


def mouse_button_callback(window: Window, button: int, action: int, mods: int) -> None:
    global left_mouse_button_pressed, right_mouse_button_pressed, middle_mouse_button_pressed

    if button == GLFW_MOUSE_BUTTON_LEFT:
        left_mouse_button_pressed = action == GLFW_PRESS
    elif button == GLFW_MOUSE_BUTTON_RIGHT:
        right_mouse_button_pressed = action == GLFW_PRESS
    elif button == GLFW_MOUSE_BUTTON_MIDDLE:
        middle_mouse_button_pressed = action == GLFW_PRESS


def main() -> None:
    if not glfwInit():
        sys.exit(1)

    window: Window = glfwCreateWindow(400, 400, __file__, None, None)
    if not window:
        glfwTerminate()
        sys.exit(1)

    glfwMakeContextCurrent(window)
    glfwSetFramebufferSizeCallback(window, update_viewport)
    glfwSetKeyCallback(window, keyboard_key_callback)
    glfwSetCursorPosCallback(window, mouse_motion_callback)
    glfwSetMouseButtonCallback(window, mouse_button_callback)
    glfwSwapInterval(1)

    startup()
    while not glfwWindowShouldClose(window):
        render(glfwGetTime())
        glfwSwapBuffers(window)
        glfwPollEvents()
    shutdown()

    glfwTerminate()


if __name__ == "__main__":
    main()
