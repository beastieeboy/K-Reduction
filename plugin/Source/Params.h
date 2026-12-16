#pragma once
#include <juce_audio_processors/juce_audio_processors.h>

namespace kp
{
inline const juce::String gain = "gain", body = "body", slay = "slay", mix = "mix", input = "input", on = "on";

inline juce::AudioProcessorValueTreeState::ParameterLayout layout()
{
    using namespace juce;
    AudioProcessorValueTreeState::ParameterLayout l;
    auto db = [] (float v, int) { return String (v, 1) + " dB"; };
    auto pct = [] (float v, int) { return String (v, 0) + " %"; };
    l.add (std::make_unique<AudioParameterFloat> (ParameterID { gain, 1 }, "Gain", NormalisableRange<float> (0.0f, 36.0f, 0.1f), 27.0f,
                                                  AudioParameterFloatAttributes().withStringFromValueFunction (db)));
    l.add (std::make_unique<AudioParameterFloat> (ParameterID { body, 1 }, "Body", NormalisableRange<float> (-10.0f, 0.0f, 0.1f), -3.5f,
                                                  AudioParameterFloatAttributes().withStringFromValueFunction (db)));
    l.add (std::make_unique<AudioParameterFloat> (ParameterID { slay, 1 }, "Slay", NormalisableRange<float> (0.0f, 100.0f, 1.0f), 100.0f,
                                                  AudioParameterFloatAttributes().withStringFromValueFunction (pct)));
    l.add (std::make_unique<AudioParameterFloat> (ParameterID { mix, 1 }, "Mix", NormalisableRange<float> (0.0f, 100.0f, 1.0f), 100.0f,
                                                  AudioParameterFloatAttributes().withStringFromValueFunction (pct)));
    l.add (std::make_unique<AudioParameterFloat> (ParameterID { input, 1 }, "Input", NormalisableRange<float> (-24.0f, 24.0f, 0.1f), 0.0f,
                                                  AudioParameterFloatAttributes().withStringFromValueFunction (db)));
    l.add (std::make_unique<AudioParameterBool> (ParameterID { on, 1 }, "Active", true));
    return l;
}
} // namespace kp
