classdef Box
    % BOX A width and a height, the box around a shape.

    properties
        Width (1,1) double = 0  % Width of the box
        Height (1,1) double = 0  % Height of the box
    end

    methods
        function obj = Box(w, h)
            % BOX Create a box.
            obj.Width = w;
            obj.Height = h;
        end
    end
end
