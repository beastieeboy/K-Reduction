#pragma once
#include <juce_audio_utils/juce_audio_utils.h>
#include "PluginProcessor.h"

namespace Theme {
    inline const juce::Colour bg     { 0xff15171c };
    inline const juce::Colour panel  { 0xff1f232a };
    inline const juce::Colour accent { 0xffe8743b };
    inline const juce::Colour text   { 0xffe6e6e6 };
    inline const juce::Colour dim    { 0xff7d8590 };
}

class KnobLook : public juce::LookAndFeel_V4 {
public:
    KnobLook();
    void drawRotarySlider(juce::Graphics&, int, int, int, int, float, float, float, juce::Slider&) override;
    void drawToggleButton(juce::Graphics&, juce::ToggleButton&, bool, bool) override;
};

class KReductionEditor : public juce::AudioProcessorEditor, private juce::Timer {
public:
    explicit KReductionEditor(KReductionProcessor&);
    ~KReductionEditor() override;
    void paint(juce::Graphics&) override;
    void resized() override;
    float grShown = 0.0f;

private:
    void timerCallback() override;
    using SA = juce::AudioProcessorValueTreeState::SliderAttachment;
    KReductionProcessor& proc;
    KnobLook look;
    juce::Slider knobs[4];
    juce::Label labels[4];
    std::unique_ptr<SA> att[4];
    juce::ToggleButton onBtn { "ON" };
    std::unique_ptr<juce::AudioProcessorValueTreeState::ButtonAttachment> onAtt;

    juce::Rectangle<int> meterArea;
};
