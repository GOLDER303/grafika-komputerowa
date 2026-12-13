#!/usr/bin/env python3
from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from glfw.GLFW import (
    GLFW_KEY_ESCAPE,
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
    GL_COLOR_BUFFER_BIT,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    GL_LINES,
    GL_MODELVIEW,
    GL_PROJECTION,
    glBegin,
    glClear,
    glClearColor,
    glColor3f,
    glEnable,
    glEnd,
    glFlush,
    glLoadIdentity,
    glMatrixMode,
    glRotatef,
    glTranslatef,
    glVertex3f,
    glViewport,
)
from OpenGL.GLU import (
    GLU_LINE,
    gluCylinder,
    gluDeleteQuadric,
    gluLookAt,
    gluNewQuadric,
    gluPerspective,
    gluQuadricDrawStyle,
    gluSphere,
)

if TYPE_CHECKING:
    from ctypes import _Pointer

    from glfw.GLFW import GLFWwindow

viewer: list[float] = [0.0, 0.0, 10.0]

theta: float = 0.0
pix2angle: float = 1.0

left_mouse_button_pressed: bool = False
mouse_x_pos_old: float = 0.0
delta_x: float = 0.0


def startup() -> None:
    update_viewport(None, 400, 400)
    glClearColor(0.0, 0.0, 0.0, 1.0)
    glEnable(GL_DEPTH_TEST)


def shutdown() -> None:
    pass


def axes() -> None:
    glBegin(GL_LINES)

    glColor3f(1.0, 0.0, 0.0)
    glVertex3f(-5.0, 0.0, 0.0)
    glVertex3f(5.0, 0.0, 0.0)

    glColor3f(0.0, 1.0, 0.0)
    glVertex3f(0.0, -5.0, 0.0)
    glVertex3f(0.0, 5.0, 0.0)

    glColor3f(0.0, 0.0, 1.0)
    glVertex3f(0.0, 0.0, -5.0)
    glVertex3f(0.0, 0.0, 5.0)

    glEnd()


def example_object() -> None:
    glColor3f(1.0, 1.0, 1.0)

    quadric = gluNewQuadric()
    gluQuadricDrawStyle(quadric, GLU_LINE)
    glRotatef(90, 1.0, 0.0, 0.0)
    glRotatef(-90, 0.0, 1.0, 0.0)

    gluSphere(quadric, 1.5, 10, 10)

    glTranslatef(0.0, 0.0, 1.1)
    gluCylinder(quadric, 1.0, 1.5, 1.5, 10, 5)
    glTranslatef(0.0, 0.0, -1.1)

    glTranslatef(0.0, 0.0, -2.6)
    gluCylinder(quadric, 0.0, 1.0, 1.5, 10, 5)
    glTranslatef(0.0, 0.0, 2.6)

    glRotatef(90, 1.0, 0.0, 1.0)
    glTranslatef(0.0, 0.0, 1.5)
    gluCylinder(quadric, 0.1, 0.0, 1.0, 5, 5)
    glTranslatef(0.0, 0.0, -1.5)
    glRotatef(-90, 1.0, 0.0, 1.0)

    glRotatef(-90, 1.0, 0.0, 1.0)
    glTranslatef(0.0, 0.0, 1.5)
    gluCylinder(quadric, 0.1, 0.0, 1.0, 5, 5)
    glTranslatef(0.0, 0.0, -1.5)
    glRotatef(90, 1.0, 0.0, 1.0)

    glRotatef(90, 0.0, 1.0, 0.0)
    glRotatef(-90, 1.0, 0.0, 0.0)
    gluDeleteQuadric(quadric)


def render(time: float) -> None:
    global theta, delta_x

    glClear(
        GL_COLOR_BUFFER_BIT
        | GL_DEPTH_BUFFER_BIT  # pyright: ignore[reportOperatorIssue]
    )
    glLoadIdentity()

    gluLookAt(viewer[0], viewer[1], viewer[2], 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)

    if left_mouse_button_pressed:
        theta += delta_x * pix2angle
        # Zużywamy przesunięcie, żeby obiekt nie obracał się dalej,
        # gdy mysz stoi w miejscu (callback nie jest wtedy wywoływany).
        delta_x = 0.0

    glRotatef(theta, 0.0, 1.0, 0.0)

    axes()
    example_object()

    glFlush()


def update_viewport(
    window: _Pointer[GLFWwindow] | None, width: int, height: int
) -> None:
    global pix2angle

    if width <= 0 or height <= 0:  # np. zminimalizowane okno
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
    window: _Pointer[GLFWwindow], key: int, scancode: int, action: int, mods: int
) -> None:
    if key == GLFW_KEY_ESCAPE and action == GLFW_PRESS:
        glfwSetWindowShouldClose(window, GLFW_TRUE)


def mouse_motion_callback(
    window: _Pointer[GLFWwindow], x_pos: float, y_pos: float
) -> None:
    global delta_x, mouse_x_pos_old

    delta_x = x_pos - mouse_x_pos_old
    mouse_x_pos_old = x_pos


def mouse_button_callback(
    window: _Pointer[GLFWwindow], button: int, action: int, mods: int
) -> None:
    global left_mouse_button_pressed

    if button == GLFW_MOUSE_BUTTON_LEFT:
        left_mouse_button_pressed = action == GLFW_PRESS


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
