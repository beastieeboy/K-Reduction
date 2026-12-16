cmake_minimum_required(VERSION 3.22)
project(KReduction VERSION 0.1.0)
set(CMAKE_CXX_STANDARD 17)
option(KRED_BUILD_TESTS "Tester offline" ON)

if(EXISTS ${CMAKE_CURRENT_SOURCE_DIR}/JUCE/CMakeLists.txt)
  add_subdirectory(JUCE)
else()
  include(FetchContent)
  FetchContent_Declare(JUCE GIT_REPOSITORY https://github.com/juce-framework/JUCE.git GIT_TAG 8.0.4 GIT_SHALLOW TRUE)
  FetchContent_MakeAvailable(JUCE)
endif()

juce_add_plugin(KReduction
  COMPANY_NAME "Kolektyw"
  PLUGIN_MANUFACTURER_CODE Kolk
  PLUGIN_CODE Kred
  FORMATS VST3 AU Standalone
  PRODUCT_NAME "K-Reduction"
  IS_SYNTH FALSE NEEDS_MIDI_INPUT FALSE NEEDS_MIDI_OUTPUT FALSE
  COPY_PLUGIN_AFTER_BUILD FALSE
  VST3_CATEGORIES Fx Dynamics
  AU_MAIN_TYPE kAudioUnitType_Effect)

target_sources(KReduction PRIVATE Source/PluginProcessor.cpp Source/PluginEditor.cpp)
target_compile_definitions(KReduction PUBLIC JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
# Bez fast-math i bez kontrakcji FMA: arytmetyka 1:1 z modelem (null).
if(NOT MSVC)
  target_compile_options(KReduction PRIVATE -ffp-contract=off -fno-fast-math)
endif()
target_link_libraries(KReduction PRIVATE juce::juce_audio_utils juce::juce_dsp
  PUBLIC juce::juce_recommended_config_flags juce::juce_recommended_lto_flags juce::juce_recommended_warning_flags)

if(KRED_BUILD_TESTS)
  add_executable(kred_cli tests/kred_cli.cpp)
  if(NOT MSVC)
    target_compile_options(kred_cli PRIVATE -ffp-contract=off)
  endif()
endif()

if(KRED_BUILD_TESTS AND NOT APPLE)
  juce_add_console_app(kred_snapshot PRODUCT_NAME "kred_snapshot")
  target_sources(kred_snapshot PRIVATE tests/snapshot.cpp Source/PluginProcessor.cpp Source/PluginEditor.cpp)
  target_compile_definitions(kred_snapshot PRIVATE JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 KRED_NO_FILTER=1)
  target_link_libraries(kred_snapshot PRIVATE juce::juce_audio_utils juce::juce_dsp)
endif()
