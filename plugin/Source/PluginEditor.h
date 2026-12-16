#pragma once
#include "PluginProcessor.h"
#include "Theme.h"

class KReductionEditor : public juce::AudioProcessorEditor, public juce::Timer
{
public:
    explicit KReductionEditor (KReductionProcessor&);
    ~KReductionEditor() override;
    void paint (juce::Graphics&) override;
    void resized() override;
private:
    void timerCallback() override;
    struct Knob { juce::Slider s; juce::Label l; std::unique_ptr<juce::AudioProcessorValueTreeState::SliderAttachment> a; };
    KReductionProcessor& proc;
    KLook look;
    std::array<Knob, 5> knobs;
    juce::ToggleButton onBtn { "Active" };
    std::unique_ptr<juce::AudioProcessorValueTreeState::ButtonAttachment> onAtt;
    float grShown = 0.0f;
    juce::Rectangle<int> meterArea;
};
