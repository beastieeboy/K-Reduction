#include "PluginEditor.h"

KReductionEditor::KReductionEditor (KReductionProcessor& p) : AudioProcessorEditor (p), proc (p)
{
    setLookAndFeel (&look);
    const char* ids[]   = { "input", "gain", "body", "slay", "mix" };
    const char* names[] = { "INPUT", "GAIN", "BODY", "SLAY", "MIX" };
    for (size_t i = 0; i < knobs.size(); ++i)
    {
        auto& k = knobs[i];
        k.s.setSliderStyle (juce::Slider::RotaryHorizontalVerticalDrag);
        k.s.setTextBoxStyle (juce::Slider::TextBoxBelow, false, 80, 18);
        k.l.setText (names[i], juce::dontSendNotification);
        k.l.setJustificationType (juce::Justification::centred);
        k.l.setFont (juce::FontOptions (13.0f, juce::Font::bold));
        k.l.setColour (juce::Label::textColourId, theme::dim);
        addAndMakeVisible (k.s); addAndMakeVisible (k.l);
        k.a = std::make_unique<juce::AudioProcessorValueTreeState::SliderAttachment> (p.apvts, ids[i], k.s);
    }
    addAndMakeVisible (onBtn);
    onAtt = std::make_unique<juce::AudioProcessorValueTreeState::ButtonAttachment> (p.apvts, kp::on, onBtn);
    setSize (600, 300);
    startTimerHz (50);
}

KReductionEditor::~KReductionEditor() { setLookAndFeel (nullptr); }

void KReductionEditor::timerCallback()
{
    const float v = proc.meterGr.load();
    grShown = v > grShown ? v : grShown + 0.25f * (v - grShown);   // szybki wzrost, łagodny spadek
    repaint (meterArea);
}

void KReductionEditor::paint (juce::Graphics& g)
{
    g.fillAll (theme::bg);
    g.setColour (theme::text);
    g.setFont (juce::FontOptions (22.0f, juce::Font::bold));
    g.drawText ("K-REDUCTION", 20, 12, 300, 30, juce::Justification::centredLeft);
    g.setColour (theme::dim);
    g.setFont (juce::FontOptions (12.0f));
    g.drawText ("gain reduction  /  arm64", 20, 38, 300, 16, juce::Justification::centredLeft);

    // miernik redukcji (0..30 dB)
    auto m = meterArea.toFloat();
    g.setColour (theme::panel); g.fillRoundedRectangle (m, 4.0f);
    const float frac = juce::jlimit (0.0f, 1.0f, grShown / 30.0f);
    g.setColour (theme::meter);
    g.fillRoundedRectangle (m.withWidth (m.getWidth() * frac), 4.0f);
    g.setColour (theme::text);
    g.setFont (juce::FontOptions (12.0f, juce::Font::bold));
    g.drawText ("GR  " + juce::String (grShown, 1) + " dB", meterArea.reduced (8, 0), juce::Justification::centredRight);
}

void KReductionEditor::resized()
{
    onBtn.setBounds (getWidth() - 110, 18, 90, 24);
    meterArea = { 20, 64, getWidth() - 40, 22 };
    auto r = getLocalBounds().withTrimmedTop (100).reduced (12, 10);
    const int w = r.getWidth() / (int) knobs.size();
    for (auto& k : knobs)
    {
        auto c = r.removeFromLeft (w);
        k.l.setBounds (c.removeFromTop (18));
        k.s.setBounds (c);
    }
}
