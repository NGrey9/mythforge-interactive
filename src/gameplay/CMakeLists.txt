cmake_minimum_required(VERSION 3.16)
project(Project54GameplayCore LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Pure Standard C++20 Decoupled Simulation Kernel (ZERO UE5 headers -> $0 GitHub Codespaces CI)
add_library(project54_gameplay_core STATIC
    core/JsonDataLoader.cpp
    core/FreeAimController.cpp
    core/SpringRecoilSolver.cpp
    core/BallisticsSolver.cpp
    core/WeaponStateMachine.cpp
    core/HealthSuppression.cpp
    core/TrueFirstPersonIK.cpp
)

target_include_directories(project54_gameplay_core
    PUBLIC
        ${CMAKE_CURRENT_SOURCE_DIR}/core
)

if (MSVC)
    target_compile_options(project54_gameplay_core PRIVATE /W4 /WX /permissive-)
else()
    target_compile_options(project54_gameplay_core PRIVATE -Wall -Wextra -Werror -Wpedantic)
endif()

# Automated Unit Test Suite verifying 120 FPS (dt=0.008s) & 20 FPS (dt=0.05s) parity
enable_testing()

add_executable(test_gameplay_core
    tests/test_gameplay_core.cpp
)

target_link_libraries(test_gameplay_core PRIVATE project54_gameplay_core)

get_filename_component(P54_DESIGN_DATA_DIR
    "${CMAKE_CURRENT_SOURCE_DIR}/../../design/gunplay/data"
    ABSOLUTE
)

target_compile_definitions(test_gameplay_core
    PRIVATE
        PROJECT54_DESIGN_DATA_DIR="${P54_DESIGN_DATA_DIR}"
)

if (MSVC)
    target_compile_options(test_gameplay_core PRIVATE /W4 /WX /permissive-)
else()
    target_compile_options(test_gameplay_core PRIVATE -Wall -Wextra -Werror -Wpedantic)
endif()

add_test(NAME GameplayCoreUnitTests COMMAND test_gameplay_core)

add_executable(test_true_fp_ik
    tests/test_true_fp_ik.cpp
)

target_link_libraries(test_true_fp_ik PRIVATE project54_gameplay_core)

target_compile_definitions(test_true_fp_ik
    PRIVATE
        PROJECT54_DESIGN_DATA_DIR="${P54_DESIGN_DATA_DIR}"
)

if (MSVC)
    target_compile_options(test_true_fp_ik PRIVATE /W4 /WX /permissive-)
else()
    target_compile_options(test_true_fp_ik PRIVATE -Wall -Wextra -Werror -Wpedantic)
endif()

add_test(NAME test_true_fp_ik COMMAND test_true_fp_ik)
