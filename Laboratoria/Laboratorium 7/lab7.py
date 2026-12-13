#!/usr/bin/env python3

import ctypes
import sys
from typing import Any

import glm
import numpy
from glfw.GLFW import (
    GLFW_CONTEXT_VERSION_MAJOR,
    GLFW_CONTEXT_VERSION_MINOR,
    GLFW_KEY_ESCAPE,
    GLFW_OPENGL_CORE_PROFILE,
    GLFW_OPENGL_PROFILE,
    GLFW_PRESS,
    GLFW_TRUE,
    glfwCreateWindow,
    glfwGetTime,
    glfwInit,
    glfwMakeContextCurrent,
    glfwPollEvents,
    glfwSetErrorCallback,
    glfwSetFramebufferSizeCallback,
    glfwSetKeyCallback,
    glfwSetWindowShouldClose,
    glfwSwapBuffers,
    glfwSwapInterval,
    glfwTerminate,
    glfwWindowHint,
    glfwWindowShouldClose,
)
from OpenGL.GL import (
    GL_ARRAY_BUFFER,
    GL_COLOR,
    GL_COMPILE_STATUS,
    GL_DEPTH_STENCIL,
    GL_DEPTH_TEST,
    GL_FALSE,
    GL_FLOAT,
    GL_FRAGMENT_SHADER,
    GL_LINK_STATUS,
    GL_SHADING_LANGUAGE_VERSION,
    GL_STATIC_DRAW,
    GL_TRIANGLES,
    GL_VERSION,
    GL_VERTEX_SHADER,
    glAttachShader,
    glBindBuffer,
    glBindVertexArray,
    glBufferData,
    glClearBufferfi,
    glClearBufferfv,
    glCompileShader,
    glCreateProgram,
    glCreateShader,
    glDeleteBuffers,
    glDeleteProgram,
    glDeleteShader,
    glDeleteVertexArrays,
    glDrawArrays,
    glDrawArraysInstanced,
    glEnable,
    glEnableVertexAttribArray,
    glGenBuffers,
    glGenVertexArrays,
    glGetProgramInfoLog,
    glGetProgramiv,
    glGetShaderInfoLog,
    glGetShaderiv,
    glGetString,
    glGetUniformLocation,
    glLinkProgram,
    glShaderSource,
    glUniform1f,
    glUniform1i,
    glUniformMatrix4fv,
    glUseProgram,
    glVertexAttribPointer,
    glViewport,
)

# Obiekty OpenGL są identyfikowane liczbami całkowitymi (0 = "brak obiektu").
rendering_program: int = 0
vertex_array_object: int = 0
vertex_buffer: int = 0

P_matrix: glm.mat4 = glm.mat4(1.0)

GRID_SIZE: int = 10
GRID_SPACING: float = 1.0

uniform_locations: dict[str, int] = {}


def compile_shaders():
    vertex_shader_source: str = """
        #version 330 core

        layout(location = 0) in vec4 position;
        layout(location = 1) in vec4 color_attribute;

        uniform mat4 M_matrix;
        uniform mat4 V_matrix;
        uniform mat4 P_matrix;

        uniform int grid_size;
        uniform float grid_spacing;

        out vec4 vertex_color;

        uint wang_hash(uint value) {
            value = (value ^ 61u) ^ (value >> 16u);
            value *= 9u;
            value = value ^ (value >> 4u);
            value *= 0x27d4eb2du;
            value = value ^ (value >> 15u);
            return value;
        }

        float rand(uint seed) {
            return float(wang_hash(seed)) / 4294967295.0;
        }

        const float deformation_strength = 0.15;

        vec4 instance_offset(int instance_id) {
            int column = instance_id % grid_size;
            int row = instance_id / grid_size;
            float grid_offset = float(grid_size - 1) * grid_spacing / 2.0;

            return vec4(
                float(column) * grid_spacing - grid_offset,
                float(row) * grid_spacing - grid_offset,
                0.0,
                0.0
            );
        }

        void main(void) {
            //ivec3 corner = ivec3(sign(position.xyz)) + 1;
            //uint seed = uint(gl_InstanceID * 27 + corner.x * 9 + corner.y * 3 + corner.z);
            uint seed = uint(gl_InstanceID * 36 + gl_VertexID);

            vec3 random_direction = vec3(
                rand(seed * 3u),
                rand(seed * 3u + 1u),
                rand(seed * 3u + 2u)
            ) * 2.0 - 1.0;

            vec4 deformed_position = vec4(
                position.xyz + random_direction * deformation_strength,
                position.w
            );

            vec4 world_position = M_matrix * deformed_position + instance_offset(gl_InstanceID);

            gl_Position = P_matrix * V_matrix * world_position;
            vertex_color = color_attribute;
        }
    """

    fragment_shader_source: str = """
        #version 330 core

        in vec4 vertex_color;

        out vec4 color;

        void main(void) {
            color = vertex_color;
        }
    """

    vertex_shader = glCreateShader(GL_VERTEX_SHADER)
    glShaderSource(vertex_shader, [vertex_shader_source])
    glCompileShader(vertex_shader)
    vertex_shader_compiled: int = glGetShaderiv(vertex_shader, GL_COMPILE_STATUS)

    if not vertex_shader_compiled:
        print("Shader compilation error:")
        print(glGetShaderInfoLog(vertex_shader).decode("UTF-8"))

    fragment_shader = glCreateShader(GL_FRAGMENT_SHADER)
    glShaderSource(fragment_shader, [fragment_shader_source])
    glCompileShader(fragment_shader)
    fragment_shader_compiled: int = glGetShaderiv(fragment_shader, GL_COMPILE_STATUS)

    if not fragment_shader_compiled:
        print("Shader compilation error:")
        print(glGetShaderInfoLog(fragment_shader).decode("UTF-8"))

    program = glCreateProgram()
    glAttachShader(program, vertex_shader)
    glAttachShader(program, fragment_shader)
    glLinkProgram(program)
    program_linked: int = glGetProgramiv(program, GL_LINK_STATUS)

    if not program_linked:
        print("Program linking error:")
        print(glGetProgramInfoLog(program).decode("UTF-8"))

    glDeleteShader(vertex_shader)
    glDeleteShader(fragment_shader)

    return program


def startup() -> None:
    global rendering_program
    global vertex_array_object
    global vertex_buffer
    global color_buffer

    print(
        "OpenGL {}, GLSL {}\n".format(
            glGetString(GL_VERSION).decode("UTF-8").split()[0],
            glGetString(GL_SHADING_LANGUAGE_VERSION).decode("UTF-8").split()[0],
        )
    )

    update_viewport(None, 400, 400)
    glEnable(GL_DEPTH_TEST)

    rendering_program = compile_shaders()  # pyright: ignore[reportAssignmentType]

    vertex_array_object = glGenVertexArrays(1)
    glBindVertexArray(vertex_array_object)

    vertex_positions: numpy.ndarray = numpy.array(
        [
            -0.25,
            +0.25,
            -0.25,
            -0.25,
            -0.25,
            -0.25,
            +0.25,
            -0.25,
            -0.25,
            +0.25,
            -0.25,
            -0.25,
            +0.25,
            +0.25,
            -0.25,
            -0.25,
            +0.25,
            -0.25,
            +0.25,
            -0.25,
            -0.25,
            +0.25,
            -0.25,
            +0.25,
            +0.25,
            +0.25,
            -0.25,
            +0.25,
            -0.25,
            +0.25,
            +0.25,
            +0.25,
            +0.25,
            +0.25,
            +0.25,
            -0.25,
            +0.25,
            -0.25,
            +0.25,
            -0.25,
            -0.25,
            +0.25,
            +0.25,
            +0.25,
            +0.25,
            -0.25,
            -0.25,
            +0.25,
            -0.25,
            +0.25,
            +0.25,
            +0.25,
            +0.25,
            +0.25,
            -0.25,
            -0.25,
            +0.25,
            -0.25,
            -0.25,
            -0.25,
            -0.25,
            +0.25,
            +0.25,
            -0.25,
            -0.25,
            -0.25,
            -0.25,
            +0.25,
            -0.25,
            -0.25,
            +0.25,
            +0.25,
            -0.25,
            -0.25,
            +0.25,
            +0.25,
            -0.25,
            +0.25,
            +0.25,
            -0.25,
            -0.25,
            +0.25,
            -0.25,
            -0.25,
            -0.25,
            -0.25,
            -0.25,
            -0.25,
            -0.25,
            +0.25,
            -0.25,
            +0.25,
            -0.25,
            +0.25,
            +0.25,
            -0.25,
            +0.25,
            +0.25,
            +0.25,
            +0.25,
            +0.25,
            +0.25,
            -0.25,
            +0.25,
            +0.25,
            -0.25,
            +0.25,
            -0.25,
        ],
        dtype="float32",
    )

    vertex_buffer = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vertex_buffer)
    glBufferData(GL_ARRAY_BUFFER, vertex_positions, GL_STATIC_DRAW)

    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(0))
    glEnableVertexAttribArray(0)

    face_colors: numpy.ndarray = numpy.array(
        [
            [1.0, 0.0, 0.0],  # tył
            [0.0, 1.0, 0.0],  # prawa
            [0.0, 0.0, 1.0],  # przód
            [1.0, 1.0, 0.0],  # lewa
            [1.0, 0.0, 1.0],  # dół
            [0.0, 1.0, 1.0],  # góra
        ],
        dtype="float32",
    )

    # każdy kolor powtórzony dla 6 wierzchołków ściany -> tablica (36, 3)
    vertex_colors: numpy.ndarray = numpy.repeat(face_colors, 6, axis=0)

    color_buffer = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, color_buffer)
    glBufferData(GL_ARRAY_BUFFER, vertex_colors, GL_STATIC_DRAW)

    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(0))
    glEnableVertexAttribArray(1)

    for uniform_name in (
        "M_matrix",
        "V_matrix",
        "P_matrix",
        "grid_size",
        "grid_spacing",
    ):
        uniform_locations[uniform_name] = glGetUniformLocation(
            rendering_program, uniform_name
        )

    glUseProgram(rendering_program)
    glUniform1i(uniform_locations["grid_size"], GRID_SIZE)
    glUniform1f(uniform_locations["grid_spacing"], GRID_SPACING)


def shutdown() -> None:
    global rendering_program
    global vertex_array_object
    global vertex_buffer

    glDeleteProgram(rendering_program)
    glDeleteVertexArrays(1, vertex_array_object)
    glDeleteBuffers(1, vertex_buffer)
    glDeleteBuffers(1, color_buffer)


def render(time: float) -> None:
    glClearBufferfv(GL_COLOR, 0, [0.0, 0.0, 0.0, 1.0])
    glClearBufferfi(GL_DEPTH_STENCIL, 0, 1.0, 0)

    M_matrix: glm.mat4 = glm.rotate(glm.mat4(1.0), time, glm.vec3(1.0, 1.0, 0.0))

    V_matrix: glm.mat4 = glm.lookAt(
        glm.vec3(0.0, 0.0, 10.0), glm.vec3(0.0, 0.0, 0.0), glm.vec3(0.0, 1.0, 0.0)
    )

    glUseProgram(rendering_program)

    glUniformMatrix4fv(
        uniform_locations["M_matrix"], 1, GL_FALSE, glm.value_ptr(M_matrix)
    )
    glUniformMatrix4fv(
        uniform_locations["V_matrix"], 1, GL_FALSE, glm.value_ptr(V_matrix)
    )
    glUniformMatrix4fv(
        uniform_locations["P_matrix"], 1, GL_FALSE, glm.value_ptr(P_matrix)
    )

    glDrawArraysInstanced(GL_TRIANGLES, 0, 36, GRID_SIZE * GRID_SIZE)


#
# def render(time: float) -> None:
#     glClearBufferfv(GL_COLOR, 0, [0.0, 0.0, 0.0, 1.0])
#     glClearBufferfi(GL_DEPTH_STENCIL, 0, 1.0, 0)
#
#     grid_size: int = 10
#     grid_spacing: float = 1.0
#
#     V_matrix: glm.mat4 = glm.lookAt(
#         glm.vec3(0.0, 0.0, 10.0),
#         glm.vec3(0.0, 0.0, 0.0),
#         glm.vec3(0.0, 1.0, 0.0)
#     )
#
#     glUseProgram(rendering_program)
#
#     M_location: int = glGetUniformLocation(rendering_program, "M_matrix")
#     V_location: int = glGetUniformLocation(rendering_program, "V_matrix")
#     P_location: int = glGetUniformLocation(rendering_program, "P_matrix")
#
#     glUniformMatrix4fv(V_location, 1, GL_FALSE, glm.value_ptr(V_matrix))
#     glUniformMatrix4fv(P_location, 1, GL_FALSE, glm.value_ptr(P_matrix))
#
#     for row in range(grid_size):
#         for column in range(grid_size):
#             position: glm.vec3 = glm.vec3(
#                 column * grid_spacing,
#                 row * grid_spacing,
#                 0.0
#             )
#
#             M_matrix: glm.mat4 = glm.translate(glm.mat4(1.0), position)
#             M_matrix = glm.rotate(M_matrix, time, glm.vec3(1.0, 1.0, 0.0))
#
#             glUniformMatrix4fv(M_location, 1, GL_FALSE, glm.value_ptr(M_matrix))
#             glDrawArrays(GL_TRIANGLES, 0, 36)


def update_viewport(window: Any, width: int, height: int) -> None:
    global P_matrix

    aspect: float = width / height
    P_matrix = glm.perspective(glm.radians(70.0), aspect, 0.1, 1000.0)

    glViewport(0, 0, width, height)


def keyboard_key_callback(
    window: Any, key: int, scancode: int, action: int, mods: int
) -> None:
    if key == GLFW_KEY_ESCAPE and action == GLFW_PRESS:
        glfwSetWindowShouldClose(window, GLFW_TRUE)


def glfw_error_callback(error: int, description: str) -> None:
    print("GLFW Error:", description)


def main() -> None:
    glfwSetErrorCallback(glfw_error_callback)

    if not glfwInit():
        sys.exit(-1)

    glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE)
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 3)
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 3)
    # Poniższą linijkę odkomentować w przypadku pracy w systemie macOS!
    # glfwWindowHint(GLFW_OPENGL_FORWARD_COMPAT, GL_TRUE)

    window: Any = glfwCreateWindow(400, 400, __file__, None, None)
    if not window:
        glfwTerminate()
        sys.exit(-1)

    glfwMakeContextCurrent(window)
    glfwSetFramebufferSizeCallback(window, update_viewport)
    glfwSetKeyCallback(window, keyboard_key_callback)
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
