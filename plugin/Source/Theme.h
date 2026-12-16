#pragma once
#include <juce_gui_basics/juce_gui_basics.h>
namespace theme
{
inline const juce::Colour bg { 0xff15171b }, panel { 0xff1e2127 }, line { 0xff2c3038 },
    text { 0xffe6e8ec }, dim { 0xff8a919e }, accent { 0xffff8a3d }, meter { 0xffff5a3d };
}

struct KLook : juce::LookAndFeel_V4
{
    KLook()
    {
        setColour (juce::Slider::textBoxTextColourId, theme::text);
        setColour (juce::Slider::textBoxOutlineColourId, juce::Colours::transparentBlack);
        setColour (juce::Label::textColourId, theme::text);
        setColour (juce::ToggleButton::textColourId, theme::text);
        setColour (juce::ToggleButton::tickColourId, theme::accent);
    }
    void drawRotarySlider (juce::Graphics& g, int x, int y, int w, int h, float pos, float a0, float a1, juce::Slider&) override
    {
        auto r = juce::Rectangle<float> ((float) x, (float) y, (float) w, (float) h).reduced (8.0f);
        const float sz = juce::jmin (r.getWidth(), r.getHeight());
        r = r.withSizeKeepingCentre (sz, sz);
        const auto c = r.getCentre();
        const float rad = sz * 0.5f, ang = a0 + pos * (a1 - a0);
        juce::Path bgArc, valArc;
        bgArc.addCentredArc (c.x, c.y, rad - 4, rad - 4, 0, a0, a1, true);
        valArc.addCentredArc (c.x, c.y, rad - 4, rad - 4, 0, a0, ang, true);
        g.setColour (theme::line);   g.strokePath (bgArc, juce::PathStrokeType (5.0f, juce::PathStrokeType::curved, juce::PathStrokeType::rounded));
        g.setColour (theme::accent); g.strokePath (valArc, juce::PathStrokeType (5.0f, juce::PathStrokeType::curved, juce::PathStrokeType::rounded));
        g.setColour (theme::panel.brighter (0.15f)); g.fillEllipse (r.reduced (12));
        juce::Path p; p.addRoundedRectangle (-1.5f, -(rad - 14), 3.0f, rad * 0.45f, 1.5f);
        g.setColour (theme::text); g.fillPath (p, juce::AffineTransform::rotation (ang).translated (c));
    }
};
