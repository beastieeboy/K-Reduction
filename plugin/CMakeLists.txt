cmake_minimum_required(VERSION 3.22)
project(KReduction VERSION 0.1.0)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(APPLE AND NOT CMAKE_OSX_ARCHITECTURES)
  set(CMAKE_OSX_ARCHITECTURES "arm64" CACHE STRING "" FORCE)
endif()
set(CMAKE_OSX_DEPLOYMENT_TARGET "11.0" CACHE STRING "")
option(KRED_BUILD_TESTS "Build offline tester" ON)

if(EXISTS ${CMAKE_CURRENT_SOURCE_DIR}/JUCE/CMakeLists.txt)
  add_subdirectory(JUCE)
else()
  include(FetchContent)
  FetchContent_Declare(JUCE GIT_REPOSITORY https://github.com/juce-framework/JUCE.git GIT_TAG 8.0.4 GIT_SHALLOW TRUE)
  FetchContent_MakeAvailable(JUCE)
endif()

juce_add_plugin(KReduction
  COMPANY_NAME "Kolektyw"
  BUNDLE_ID "pl.kolektyw.kreduction"
  PLUGIN_MANUFACTURER_CODE Kolk
  PLUGIN_CODE Kred
  FORMATS VST3 AU Standalone
  PRODUCT_NAME "K-Reduction"
  IS_SYNTH FALSE
  NEEDS_MIDI_INPUT FALSE
  NEEDS_MIDI_OUTPUT FALSE
  COPY_PLUGIN_AFTER_BUILD FALSE
  VST3_CATEGORIES Fx Dynamics
  AU_MAIN_TYPE kAudioUnitType_Effect)

target_sources(KReduction PRIVATE Source/PluginProcessor.cpp Source/PluginEditor.cpp)
target_compile_definitions(KReduction PUBLIC JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0 JUCE_DISPLAY_SPLASH_SCREEN=0)
target_link_libraries(KReduction PRIVATE juce::juce_audio_utils juce::juce_dsp
  PUBLIC juce::juce_recommended_config_flags juce::juce_recommended_lto_flags juce::juce_recommended_warning_flags)
# null C++ vs Python wymaga tej samej arytmetyki: bez fast-math, bez kontrakcji FMA
target_compile_options(KReduction PRIVATE -fno-fast-math -ffp-contract=off)

if(KRED_BUILD_TESTS)
  juce_add_console_app(KRedTester PRODUCT_NAME "KRedTester")
  target_sources(KRedTester PRIVATE tests/Tester.cpp Source/PluginProcessor.cpp Source/PluginEditor.cpp)
  target_include_directories(KRedTester PRIVATE Source)
  target_compile_definitions(KRedTester PRIVATE JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 KRED_TESTER=1 JucePlugin_Name="K-Reduction")
  target_link_libraries(KRedTester PRIVATE juce::juce_audio_utils juce::juce_dsp juce::juce_audio_formats
    PUBLIC juce::juce_recommended_config_flags juce::juce_recommended_warning_flags)
  target_compile_options(KRedTester PRIVATE -fno-fast-math -ffp-contract=off)
endif()
