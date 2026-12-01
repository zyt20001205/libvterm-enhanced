cmake_minimum_required(VERSION 3.31)

project(libvterm-enhanced LANGUAGES C)

set(CMAKE_C_STANDARD 99)
set(CMAKE_AUTOMOC OFF)
set(CMAKE_AUTORCC OFF)
set(CMAKE_AUTOUIC OFF)

find_package(ICU REQUIRED COMPONENTS i18n uc)

file(GLOB VTERM_SOURCES CONFIGURE_DEPENDS
        "${CMAKE_CURRENT_SOURCE_DIR}/src/*.c"
)

add_library(libvterm-enhanced STATIC ${VTERM_SOURCES})
set_target_properties(libvterm-enhanced PROPERTIES PREFIX "")

target_include_directories(libvterm-enhanced PUBLIC
        "${CMAKE_CURRENT_SOURCE_DIR}/include"
)

target_link_libraries(libvterm-enhanced PRIVATE
        ICU::i18n
        ICU::uc
)

if (CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(libvterm-enhanced PRIVATE -Wno-attributes)
endif ()

if (PROJECT_IS_TOP_LEVEL)
    include(CTest)
    if (BUILD_TESTING)
        find_package(Perl REQUIRED)
        add_executable(vterm-test-harness t/harness.c)
        target_link_libraries(vterm-test-harness PRIVATE libvterm-enhanced)

        file(GLOB VTERM_TESTS CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/t/*.test")
        foreach (test_file IN LISTS VTERM_TESTS)
            cmake_path(GET test_file STEM test_name)
            add_test(NAME "${test_name}"
                    COMMAND "${PERL_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/t/run-test.pl"
                            -e "./$<TARGET_FILE_NAME:vterm-test-harness>" "${test_file}"
                    WORKING_DIRECTORY "$<TARGET_FILE_DIR:vterm-test-harness>")
        endforeach ()
    endif ()
endif ()
