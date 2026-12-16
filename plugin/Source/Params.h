#pragma once
#include <juce_audio_utils/juce_audio_utils.h>

namespace ParamID {
    inline constexpr const char* gain = "gain";
    inline constexpr const char* body = "body";
    inline constexpr const char* slay = "slay";
    inline constexpr const char* mix  = "mix";
    inline constexpr const char* on   = "on";
}

inline juce::AudioProcessorValueTreeState::ParameterLayout createLayout() {
    using namespace juce;
    std::vector<std::unique_ptr<RangedAudioParameter>> p;
    p.push_back(std::make_unique<AudioParameterFloat>(ParameterID { ParamID::gain, 1 }, "Gain",
        NormalisableRange<float>(0.0f, 36.0f, 0.1f), 27.0f, AudioParameterFloatAttributes().withLabel("dB")));
    p.push_back(std::make_unique<AudioParameterFloat>(ParameterID { ParamID::body, 1 }, "Body",
        NormalisableRange<float>(-10.0f, 0.0f, 0.1f), -3.5f, AudioParameterFloatAttributes().withLabel("dB")));
    p.push_back(std::make_unique<AudioParameterFloat>(ParameterID { ParamID::slay, 1 }, "Slay",
        NormalisableRange<float>(0.0f, 100.0f, 0.1f), 100.0f, AudioParameterFloatAttributes().withLabel("%")));
    p.push_back(std::make_unique<AudioParameterFloat>(ParameterID { ParamID::mix, 1 }, "Mix",
        NormalisableRange<float>(0.0f, 100.0f, 0.1f), 100.0f, AudioParameterFloatAttributes().withLabel("%")));
    p.push_back(std::make_unique<AudioParameterBool>(ParameterID { ParamID::on, 1 }, "On", true));
    return { p.begin(), p.end() };
}
