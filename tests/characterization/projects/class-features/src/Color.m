classdef Color
    % COLOR An enumeration with arguments.
    properties
        R % R Red part.
        G % G Green part.
        B % B Blue part.
    end
    methods
        function c = Color(r, g, b)
            % COLOR Make a color.
            c.R = r; c.G = g; c.B = b;
        end
    end
    enumeration
        Red (1, 0, 0) % RED Pure red.
        Gray (0.5, 0.5, 0.5) % GRAY Half of each.
        Black (0, 0, 0)
    end
end
