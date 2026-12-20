classdef (Abstract) Left < zoo.Top
    % LEFT The left side of the diamond.
    properties
        leftProp % LEFTPROP A property of Left.
    end
    methods
        function speak(obj)
            % SPEAK Left speaks.
        end
    end
    methods (Abstract)
        jump(obj) % JUMP An abstract method of Left.
    end
end
