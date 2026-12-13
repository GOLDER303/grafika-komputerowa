#!/usr/bin/env python3
import math
import sys
from typing import TYPE_CHECKING, Any, NamedTuple

from glfw.GLFW import (
    GLFW_KEY_1,
    GLFW_KEY_2,
    GLFW_KEY_3,
    GLFW_KEY_4,
    GLFW_KEY_5,
    GLFW_KEY_ESCAPE,
    GLFW_KEY_T,
    GLFW_MOUSE_BUTTON_LEFT,
    GLFW_PRESS,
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
    GL_CULL_FACE,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    GL_DIFFUSE,
    GL_FRONT,
    GL_LIGHT0,
    GL_LIGHTING,
    GL_LINEAR,
    GL_LINEAR_ATTENUATION,
    GL_MODELVIEW,
    GL_MODULATE,
    GL_POSITION,
    GL_PROJECTION,
    GL_QUADRATIC_ATTENUATION,
    GL_RGB,
    GL_SHININESS,
    GL_SMOOTH,
    GL_SPECULAR,
    GL_TEXTURE_2D,
    GL_TEXTURE_ENV,
    GL_TEXTURE_ENV_MODE,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_TRIANGLES,
    GL_UNSIGNED_BYTE,
    glBegin,
    glClear,
    glClearColor,
    glEnable,
    glEnd,
    glFlush,
    glLightf,
    glLightfv,
    glLoadIdentity,
    glMaterialf,
    glMaterialfv,
    glMatrixMode,
    glNormal3f,
    glRotatef,
    glShadeModel,
    glTexCoord2f,
    glTexEnvi,
    glTexImage2D,
    glTexParameteri,
    glVertex3f,
    glViewport,
)
from OpenGL.GLU import gluLookAt, gluPerspective
from PIL import Image

Vec2 = tuple[float, float]
Vec3 = tuple[float, float, float]

face_visible: list[bool] = [True, True, True, True, True]
face_toggle_keys: list[int] = [
    GLFW_KEY_1,
    GLFW_KEY_2,
    GLFW_KEY_3,
    GLFW_KEY_4,
    GLFW_KEY_5,
]

viewer: list[float] = [0.0, 6.0, 10.0]

theta: float = 0.0
pix2angle: float = 1.0

left_mouse_button_pressed: int = 0
mouse_x_pos_old: float = 0.0
delta_x: float = 0.0

mat_ambient: list[float] = [1.0, 1.0, 1.0, 1.0]
mat_diffuse: list[float] = [1.0, 1.0, 1.0, 1.0]
mat_specular: list[float] = [1.0, 1.0, 1.0, 1.0]
mat_shininess: float = 20.0

light_ambient: list[float] = [0.1, 0.1, 0.0, 1.0]
light_diffuse: list[float] = [0.8, 0.8, 0.0, 1.0]
light_specular: list[float] = [1.0, 1.0, 1.0, 1.0]
light_position: list[float] = [0.0, 0.0, 10.0, 1.0]

att_constant: float = 1.0
att_linear: float = 0.05
att_quadratic: float = 0.001


class TextureData(NamedTuple):
    width: int
    height: int
    pixels: bytes


texture_paths: list[str] = ["tekstura.tga", "tekstura2.tga"]
textures: list[TextureData] = []
current_texture_index: int = 0

egg_half_height: float = 5.0


def startup() -> None:
    update_viewport(None, 400, 400)
    glClearColor(0.0, 0.0, 0.0, 1.0)
    glEnable(GL_DEPTH_TEST)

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

    glShadeModel(GL_SMOOTH)
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)

    glEnable(GL_TEXTURE_2D)
    glEnable(GL_CULL_FACE)
    glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

    textures.extend(load_texture_data(path) for path in texture_paths)
    upload_texture(textures[current_texture_index])


def shutdown() -> None:
    pass


def load_texture_data(path: str) -> TextureData:
    image: Image.Image = Image.open(path).convert("RGB")
    return TextureData(
        width=image.size[0],
        height=image.size[1],
        pixels=image.tobytes("raw", "RGB", 0, -1),
    )


def upload_texture(texture: TextureData) -> None:
    glTexImage2D(
        GL_TEXTURE_2D,
        0,
        3,
        texture.width,
        texture.height,
        0,
        GL_RGB,
        GL_UNSIGNED_BYTE,
        texture.pixels,
    )


def draw_textured_square(side_length: float) -> None:
    half_side: float = side_length / 2.0

    left: float = -half_side
    right: float = half_side
    bottom: float = -half_side
    top: float = half_side

    glBegin(GL_TRIANGLES)

    glTexCoord2f(0.0, 0.0)
    glVertex3f(left, bottom, 0.0)
    glTexCoord2f(1.0, 0.0)
    glVertex3f(right, bottom, 0.0)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(right, top, 0.0)

    glTexCoord2f(0.0, 0.0)
    glVertex3f(left, bottom, 0.0)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(right, top, 0.0)
    glTexCoord2f(0.0, 1.0)
    glVertex3f(left, top, 0.0)

    glEnd()


def get_up_vector() -> tuple[float, float, float]:
    looking_straight_down: bool = abs(viewer[0]) < 1e-6 and abs(viewer[2]) < 1e-6
    if looking_straight_down:
        return (0.0, 0.0, -1.0)
    return (0.0, 1.0, 0.0)


def triangle_normal(vertex_a: Vec3, vertex_b: Vec3, vertex_c: Vec3) -> Vec3:
    edge_ab: Vec3 = (
        vertex_b[0] - vertex_a[0],
        vertex_b[1] - vertex_a[1],
        vertex_b[2] - vertex_a[2],
    )

    edge_ac: Vec3 = (
        vertex_c[0] - vertex_a[0],
        vertex_c[1] - vertex_a[1],
        vertex_c[2] - vertex_a[2],
    )

    normal_x: float = edge_ab[1] * edge_ac[2] - edge_ab[2] * edge_ac[1]
    normal_y: float = edge_ab[2] * edge_ac[0] - edge_ab[0] * edge_ac[2]
    normal_z: float = edge_ab[0] * edge_ac[1] - edge_ab[1] * edge_ac[0]

    length: float = math.sqrt(normal_x**2 + normal_y**2 + normal_z**2)
    if length < 1e-9:
        return (0.0, 1.0, 0.0)
    return (normal_x / length, normal_y / length, normal_z / length)


def draw_triangle(
    vertices: tuple[Vec3, Vec3, Vec3],
    tex_coords: tuple[Vec2, Vec2, Vec2],
) -> None:
    glNormal3f(*triangle_normal(*vertices))

    for vertex, tex_coord in zip(vertices, tex_coords):
        glTexCoord2f(*tex_coord)
        glVertex3f(*vertex)


def draw_textured_pyramid(half_side: float, height: float) -> None:
    base_y: float = -height / 2.0
    apex_y: float = height / 2.0

    corner_a: Vec3 = (-half_side, base_y, half_side)
    corner_b: Vec3 = (half_side, base_y, half_side)
    corner_c: Vec3 = (half_side, base_y, -half_side)
    corner_d: Vec3 = (-half_side, base_y, -half_side)

    apex: Vec3 = (0.0, apex_y, 0.0)

    tex_a: Vec2 = (0.0, 0.0)
    tex_b: Vec2 = (1.0, 0.0)
    tex_c: Vec2 = (1.0, 1.0)
    tex_d: Vec2 = (0.0, 1.0)
    tex_apex: Vec2 = (0.5, 0.5)

    glBegin(GL_TRIANGLES)

    if face_visible[0]:
        draw_triangle((corner_a, corner_b, apex), (tex_a, tex_b, tex_apex))
    if face_visible[1]:
        draw_triangle((corner_b, corner_c, apex), (tex_b, tex_c, tex_apex))
    if face_visible[2]:
        draw_triangle((corner_c, corner_d, apex), (tex_c, tex_d, tex_apex))
    if face_visible[3]:
        draw_triangle((corner_d, corner_a, apex), (tex_d, tex_a, tex_apex))

    if face_visible[4]:
        draw_triangle((corner_a, corner_d, corner_c), (tex_a, tex_d, tex_c))
        draw_triangle((corner_a, corner_c, corner_b), (tex_a, tex_c, tex_b))

    glEnd()


def egg_point(u: float, v: float) -> Vec3:
    radius: float = -90.0 * u**5 + 225.0 * u**4 - 270.0 * u**3 + 180.0 * u**2 - 45.0 * u
    x: float = radius * math.cos(math.pi * v)
    y: float = 160.0 * u**4 - 320.0 * u**3 + 160.0 * u**2
    z: float = radius * math.sin(math.pi * v)
    return (x, y - egg_half_height, z)


def egg_tex_coord(u: float, v: float) -> Vec2:
    tex_x: float = 1.0 - v
    tex_y: float = 2.0 * u if u <= 0.5 else 2.0 * (1.0 - u)
    return (tex_x, tex_y)


def draw_textured_egg(segments: int) -> None:
    if segments % 2 != 0:
        raise ValueError("segments musi być parzyste (podział w u = 0.5)")

    glBegin(GL_TRIANGLES)
    for u_index in range(segments):
        u_low: float = u_index / segments
        u_high: float = (u_index + 1) / segments
        is_front_half: bool = u_low >= 0.5

        for v_index in range(segments):
            v_low: float = v_index / segments
            v_high: float = (v_index + 1) / segments

            point_00: Vec3 = egg_point(u_low, v_low)
            point_01: Vec3 = egg_point(u_low, v_high)
            point_10: Vec3 = egg_point(u_high, v_low)
            point_11: Vec3 = egg_point(u_high, v_high)

            tex_00: Vec2 = egg_tex_coord(u_low, v_low)
            tex_01: Vec2 = egg_tex_coord(u_low, v_high)
            tex_10: Vec2 = egg_tex_coord(u_high, v_low)
            tex_11: Vec2 = egg_tex_coord(u_high, v_high)

            if is_front_half:
                draw_triangle((point_00, point_01, point_10), (tex_00, tex_01, tex_10))
                draw_triangle((point_10, point_01, point_11), (tex_10, tex_01, tex_11))
            else:
                draw_triangle((point_00, point_10, point_01), (tex_00, tex_10, tex_01))
                draw_triangle((point_10, point_11, point_01), (tex_10, tex_11, tex_01))
    glEnd()


def render(time: float) -> None:
    global theta

    glClear(
        GL_COLOR_BUFFER_BIT
        | GL_DEPTH_BUFFER_BIT  # pyright: ignore[reportOperatorIssue]
    )
    glLoadIdentity()

    up_x, up_y, up_z = get_up_vector()
    gluLookAt(viewer[0], viewer[1], viewer[2], 0.0, 0.0, 0.0, up_x, up_y, up_z)

    if left_mouse_button_pressed:
        theta += delta_x * pix2angle

    glRotatef(theta, 0.0, 1.0, 0.0)

    # draw_textured_square(10.0)
    # draw_textured_pyramid(5.0, 8.0)
    draw_textured_egg(40)

    glFlush()


def update_viewport(window: Any | None, width: int, height: int) -> None:
    global pix2angle
    pix2angle = 360.0 / width

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()

    gluPerspective(70, 1.0, 0.1, 300.0)

    if width <= height:
        glViewport(0, int((height - width) / 2), width, width)
    else:
        glViewport(int((width - height) / 2), 0, height, height)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()


def keyboard_key_callback(
    window: Any, key: int, scancode: int, action: int, mods: int
) -> None:
    if key == GLFW_KEY_ESCAPE and action == GLFW_PRESS:
        glfwSetWindowShouldClose(window, GLFW_TRUE)
    if action == GLFW_PRESS and key in face_toggle_keys:
        face_index: int = face_toggle_keys.index(key)
        face_visible[face_index] = not face_visible[face_index]
    if key == GLFW_KEY_T and action == GLFW_PRESS:
        global current_texture_index
        current_texture_index = (current_texture_index + 1) % len(textures)
        upload_texture(textures[current_texture_index])


def mouse_motion_callback(window: Any, x_pos: float, y_pos: float) -> None:
    global delta_x
    global mouse_x_pos_old

    delta_x = x_pos - mouse_x_pos_old
    mouse_x_pos_old = x_pos


def mouse_button_callback(window: Any, button: int, action: int, mods: int) -> None:
    global left_mouse_button_pressed

    if button == GLFW_MOUSE_BUTTON_LEFT and action == GLFW_PRESS:
        left_mouse_button_pressed = 1
    else:
        left_mouse_button_pressed = 0


def main() -> None:
    if not glfwInit():
        sys.exit(-1)

    window = glfwCreateWindow(400, 400, __file__, None, None)
    if not window:
        glfwTerminate()
        sys.exit(-1)

    glfwMakeContextCurrent(window)
    _ = glfwSetFramebufferSizeCallback(window, update_viewport)
    _ = glfwSetKeyCallback(window, keyboard_key_callback)
    _ = glfwSetCursorPosCallback(window, mouse_motion_callback)
    _ = glfwSetMouseButtonCallback(window, mouse_button_callback)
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
